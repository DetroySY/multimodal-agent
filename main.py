"""
项目入口脚本
"""
import argparse


def main():
    parser = argparse.ArgumentParser(description="多模态智能体启动器")
    parser.add_argument("mode", choices=["web", "api", "test"], help="运行模式")
    parser.add_argument("--port", type=int, default=7860, help="web 端口")
    args = parser.parse_args()

    if args.mode == "web":
        from app import demo
        demo.launch(server_name="0.0.0.0", server_port=args.port)
    elif args.mode == "api":
        import uvicorn
        from api.server import app
        uvicorn.run(app, host="0.0.0.0", port=8000)
    elif args.mode == "test":
        # 跑基础自测
        from tests.test_basic import run_all
        run_all()


if __name__ == "__main__":
    main()