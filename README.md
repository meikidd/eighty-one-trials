# 八十一难 · Eighty-One Trials

一款以《西游记》为背景的手绘风塔防游戏，在浏览器里运行，手机和电脑都能玩。

- 总设计书：[PROMPT.md](PROMPT.md)
- 设计文档（数值、清单、美术规范）：[docs/DESIGN.md](docs/DESIGN.md)
- 开发计划和进度：[PLAN.md](PLAN.md)

## 运行游戏

需要 Node.js 20.19 或更新版本。

```bash
npm install
npm run dev        # 本地开发服务器
npm run build      # 类型检查并构建到 dist/
npm test           # 单元测试
```

## 素材流水线

美术和音频通过 [fal](https://fal.ai) 批量生成，脚本在 `tools/`，需要 Python 3 和 `pip install -r tools/requirements.txt`。

1. 在项目根目录建 `.env.local`，写入 `FAL_KEY=你的密钥`（这个文件不会进 git）。
2. 检查密钥：`python3 tools/fal.py check`
3. 运行一批生成任务：`python3 tools/gen.py tools/specs/<批次>.json --dry-run`，先看任务数和预估费用，再去掉 `--dry-run` 正式运行。预估超过 $30 的批次需要加 `--yes`。

原始生成结果在 `art-src/`（不进 git），打包后的素材在 `public/assets/`。
