"""
FastAPI 后端服务
- REST API: /chat /chat_multimodal /reset /profile /wrongbook
- WebSocket: /ws (流式输出)
- SSE: /stream (Server-Sent Events)

启动: uvicorn api.server:app --reload --port 8000
"""
from __future__ import annotations

import asyncio
import base64
import json
import tempfile
from typing import Optional, AsyncIterator

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

from loguru import logger

from core.agent import MultimodalAgent, AgentRequest
from core.langgraph_agent import MultimodalGraph
from core.profile import get_manager as profile_manager
from core.wrongbook import get_book as wrongbook_manager
from core.user_manager import get_user_manager as user_manager_fn


app = FastAPI(
    title="多模态智能体 API",
    version="0.2.0",
    description="基于 VLM + 语音 + 情感 + 记忆的多智能体学习伴侣",
)

# ---------- 单例 ----------
# 单 Agent 版本（兼容旧接口，延迟初始化避免无 API Key 时启动失败）
_agent = None


def get_agent():
    global _agent
    if _agent is None:
        _agent = MultimodalAgent(user_id="api_user")
    return _agent


# LangGraph 多智能体版本（延迟初始化避免无 API Key 时启动失败）
_graph_agent = None


def get_graph_agent():
    global _graph_agent
    if _graph_agent is None:
        _graph_agent = MultimodalGraph()
    return _graph_agent


# ============ Schema ============
class ChatRequest(BaseModel):
    text: Optional[str] = None
    user_id: str = "default"
    image_base64: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    emotion: Optional[dict] = None
    vlm_description: Optional[str] = None
    memory_hits: Optional[list] = None
    audio_base64: Optional[str] = None
    intent: Optional[str] = None


class WrongQuestionItem(BaseModel):
    question: str
    answer: str
    score: int
    feedback: str = ""
    knowledge: str = ""


class ProfileUpdateRequest(BaseModel):
    knowledge: str
    correct: bool


# ============ 基础路由 ============
@app.get("/")
def root():
    return {
        "status": "ok",
        "name": "多模态智能体学习伴侣",
        "version": "0.2.0",
        "endpoints": ["/chat", "/chat_multimodal", "/stream", "/ws", "/profile", "/wrongbook", "/docs"],
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


# ============ 聊天接口 ============
@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """普通聊天接口（多智能体版本）"""
    image_path = _save_b64_image(req.image_base64) if req.image_base64 else None

    try:
        result = graph_agent.run(
            user_input=req.text or "",
            image_path=image_path,
            user_id=req.user_id,
        )
    except Exception as e:
        logger.exception("chat error")
        raise HTTPException(status_code=500, detail=str(e))

    audio_b64 = _read_audio_b64(result.get("audio_reply_path"))
    return ChatResponse(
        reply=result.get("final_reply", ""),
        emotion=result.get("emotion"),
        vlm_description=result.get("vlm_desc"),
        memory_hits=result.get("memory_hits"),
        audio_base64=audio_b64,
        intent=result.get("intent"),
    )


@app.post("/chat_multimodal")
async def chat_multimodal(
    text: Optional[str] = Form(None),
    user_id: str = Form("default"),
    image: Optional[UploadFile] = File(None),
    audio: Optional[UploadFile] = File(None),
):
    """完整多模态：文本 + 图片 + 语音"""
    image_path = None
    audio_bytes = None

    if image:
        suffix = "." + image.filename.split(".")[-1] if image.filename else ".png"
        tmp = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
        tmp.write(await image.read())
        tmp.close()
        image_path = tmp.name

    if audio:
        audio_bytes = await audio.read()

    # 音频转写（如果有）
    text_input = text or ""
    audio_path = None
    if audio_bytes:
        audio_path = tempfile.mktemp(suffix=".wav")
        with open(audio_path, "wb") as f:
            f.write(audio_bytes)

    try:
        result = graph_agent.run(
            user_input=text_input,
            image_path=image_path,
            audio_path=audio_path,
            user_id=user_id,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    audio_b64 = _read_audio_b64(result.get("audio_reply_path"))
    return {
        "reply": result.get("final_reply", ""),
        "emotion": result.get("emotion"),
        "vlm_description": result.get("vlm_desc"),
        "memory_hits": result.get("memory_hits"),
        "intent": result.get("intent"),
        "audio_base64": audio_b64,
    }


# ============ SSE 流式接口 ============
@app.post("/stream")
async def stream(req: ChatRequest):
    """Server-Sent Events 流式输出"""
    image_path = _save_b64_image(req.image_base64) if req.image_base64 else None

    async def event_generator() -> AsyncIterator[str]:
        try:
            # 多智能体：分阶段推送
            yield f"data: {json.dumps({'event': 'start', 'intent': 'processing'}, ensure_ascii=False)}\n\n"
            await asyncio.sleep(0.05)

            # 复用 LangGraph 流式能力
            initial = {
                "user_input": req.text or "",
                "image_path": image_path,
                "user_id": req.user_id,
                "messages": [],
            }

            step_count = 0
            for event in graph_agent.graph.stream(initial):
                step_count += 1
                node_name = list(event.keys())[0] if event else "unknown"
                state = list(event.values())[0] if event else {}
                yield f"data: {json.dumps({'event': 'step', 'node': node_name, 'step': step_count}, ensure_ascii=False)}\n\n"
                await asyncio.sleep(0.05)

                # 若走到了最终回复节点，推送内容
                if "final_reply" in state and state["final_reply"]:
                    text = state["final_reply"]
                    # 切成小块模拟流式
                    chunk_size = 10
                    for i in range(0, len(text), chunk_size):
                        chunk = text[i:i + chunk_size]
                        yield f"data: {json.dumps({'event': 'token', 'content': chunk}, ensure_ascii=False)}\n\n"
                        await asyncio.sleep(0.02)

            yield f"data: {json.dumps({'event': 'done'}, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'event': 'error', 'detail': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ============ WebSocket 接口 ============
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket 双向通信（流式回复）"""
    await websocket.accept()
    user_id = "ws_user"
    try:
        while True:
            data = await websocket.receive_json()
            text = data.get("text", "")
            image_b64 = data.get("image_base64")
            image_path = _save_b64_image(image_b64) if image_b64 else None

            await websocket.send_json({"event": "start"})

            # 运行工作流
            initial = {
                "user_input": text,
                "image_path": image_path,
                "user_id": user_id,
                "messages": [],
            }

            final_reply = ""
            for event in graph_agent.graph.stream(initial):
                node_name = list(event.keys())[0] if event else "unknown"
                state = list(event.values())[0] if event else {}
                await websocket.send_json({"event": "step", "node": node_name})

                # 流式推送回复
                if "final_reply" in state and state["final_reply"]:
                    final_reply = state["final_reply"]
                    # 按 token 推
                    for i in range(0, len(final_reply), 8):
                        await websocket.send_json({
                            "event": "token",
                            "content": final_reply[i:i + 8],
                        })
                        await asyncio.sleep(0.02)

            await websocket.send_json({"event": "done", "reply": final_reply})

    except WebSocketDisconnect:
        logger.info(f"WS 断开: {user_id}")
    except Exception as e:
        logger.exception("WS error")
        await websocket.close(code=1011, reason=str(e))


# ============ 学习者画像 ============
@app.get("/profile/{user_id}")
def get_profile(user_id: str):
    pm = profile_manager()
    p = pm.get(user_id)
    return p.to_dict()


@app.post("/profile/{user_id}/update")
def update_profile(user_id: str, req: ProfileUpdateRequest):
    pm = profile_manager()
    pm.update(user_id, {"knowledge": req.knowledge, "correct": req.correct})
    return {"status": "ok"}


@app.get("/profile/{user_id}/summary")
def profile_summary(user_id: str):
    pm = profile_manager()
    return {"summary": pm.summary(user_id)}


# ============ 错题本 ============
@app.get("/wrongbook/{user_id}")
def list_wrong(user_id: str, only_unreviewed: bool = False):
    wb = wrongbook_manager()
    items = wb.list_all(user_id, only_unreviewed=only_unreviewed)
    return {
        "total": len(items),
        "items": [q.to_dict() for q in items],
        "stats": wb.stats(user_id),
    }


@app.post("/wrongbook/{user_id}/add")
def add_wrong(user_id: str, req: WrongQuestionItem):
    wb = wrongbook_manager()
    q = wb.add(
        user_id=user_id,
        question=req.question,
        answer=req.answer,
        score=req.score,
        feedback=req.feedback,
        knowledge=req.knowledge,
    )
    return {"id": q.id, "status": "added"}


@app.post("/wrongbook/{user_id}/review/{question_id}")
def mark_reviewed(user_id: str, question_id: str):
    wb = wrongbook_manager()
    wb.mark_reviewed(user_id, question_id)
    return {"status": "ok"}


@app.get("/wrongbook/{user_id}/weak_points")
def weak_points(user_id: str, top_k: int = 5):
    wb = wrongbook_manager()
    return {"weak_points": wb.get_weak_points(user_id, top_k)}


# ============ 重置 ============
@app.post("/reset/{user_id}")
def reset_memory(user_id: str):
    try:
        agent = get_agent()
        if user_id == agent.memory.user_id:
            agent.reset()
    except Exception:
        pass
    return {"status": "ok", "user_id": user_id}


# ============ 用户管理 ============
class RegisterRequest(BaseModel):
    username: str
    nickname: str = ""
    role: str = "student"
    grade: str = ""


class LoginRequest(BaseModel):
    username: str


@app.post("/user/register")
def register_user(req: RegisterRequest):
    um = user_manager_fn()
    try:
        user = um.register(req.username, req.nickname, req.role, req.grade)
        return {"status": "ok", "user": user.to_dict()}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/user/login")
def login_user(req: LoginRequest):
    um = user_manager_fn()
    user = um.login(req.username)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    return {"status": "ok", "user": user.to_dict()}


@app.get("/user/{username}")
def get_user(username: str):
    um = user_manager_fn()
    user = um.get(username)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    return user.to_dict()


@app.get("/users")
def list_users(role: Optional[str] = None):
    um = user_manager_fn()
    users = um.list_users(role=role)
    return {"total": len(users), "users": [u.to_dict() for u in users]}


# ============ 工具 ============
def _save_b64_image(image_b64: str) -> str:
    if "," in image_b64:
        image_b64 = image_b64.split(",", 1)[1]
    img_bytes = base64.b64decode(image_b64)
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    tmp.write(img_bytes)
    tmp.close()
    return tmp.name


def _read_audio_b64(path: str) -> Optional[str]:
    if not path:
        return None
    try:
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    except Exception:
        return None


# ============ 启动 ============
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)