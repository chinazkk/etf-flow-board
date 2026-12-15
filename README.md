# 国家队资金动向观测 · 盘中宽基 ETF 资金看板

盘中跟踪国家队（中央汇金、证金等）资金动向的开源观测看板：聚合 20 只核心宽基 ETF（沪深300 / 上证50 / 科创50 / 创业板 / 中证500 / 中证1000 / 中证A500 等）的**二级市场成交额**与**申赎净流入**，辅助观察与推断盘中大额买盘及托底行为。7 图 2 表，A 股习惯**红涨绿跌**。

> **盘中实时异动，一眼看到**：不再盯着 20 只 ETF 的数字发呆——7 大宽基各自跑对数正态异动检测，哪条放量就哪条标红，多宽基同窗共振直接弹出提示。下面这段 40 秒演示从第 1 秒就把异动打到脸上。

- **分钟级观测与分宽基异动雷达**：盘中按分钟汇总 20 只宽基 ETF 成交额并叠加上证综指分时，同时按 7 大核心宽基（沪深300 / 上证50 / 中证500 / 中证1000 / 科创50 / 创业板 / 中证A500）拆分独立监测；点选卡片联动切换分钟图、累计图与成分表，基于近 20 日同 5 分钟时点对数正态分布识别盘中放量脉冲（z≥2.8、倍数≥3×、绝对成交额门槛，屏蔽开/尾盘 5 分钟，5 分钟防闪灭保持、全天红标留存）并识别多宽基同窗共振，附 T+1 份额净申赎交叉印证（严守二级成交额≠申赎净流入）。
- **托底信号**：对比历史上 57 个单日净流入超 100 亿元的托底日与近期交易日，水平虚线直指最新值，一眼判断当前量能与申赎所处水位。
- **日度全景**：回溯 2023-10 以来的日度成交额与申赎净流入、全市场 12 类宽基 ETF 堆积走势，以及近一个月分类净流入热力表。

<p align="center">
  <video src="docs/screenshots/06-promo-voiced.mp4" controls playsinline muted loop width="100%" poster="docs/screenshots/01-overview.jpg">
    你的浏览器不支持内嵌视频，<a href="docs/screenshots/06-promo-voiced.mp4">点此下载演示视频</a>。
  </video>
</p>

<p align="center">
  <img src="docs/screenshots/05-anomaly-live.gif" alt="盘中异动雷达演示：依次点选全部/沪深300/中证500/中证1000/科创50，异动次数红标与详情条实时切换（2026-12-15 真实盘中数据）" width="100%">
</p>

> **零外部依赖 · clone 即跑**：仅依赖 `Flask + requests`，无数据库、无 Redis、无账号体系，离线历史快照随仓库自带，不配置任何外部服务也能直接出图。克隆后运行 `python app.py`，浏览器打开 `http://127.0.0.1:8000` 即可体验完整交互。

---

## 效果预览

> 截图与动图采自本地服务真实渲染结果，盘中分时、异动雷达与单只 ETF 表现为 **2026-12-15** 收盘数据（当日科创50 9 次异动、中证1000 6 次、中证500 5 次、沪深300 4 次，10:41–10:49 多宽基共振），历史日度净流入使用仓库内置静态快照（截至 **2026-10-22**）；仅作界面展示，不代表实时行情。完整交互请运行 `python app.py`。演示视频见 [06-promo-voiced.mp4](docs/screenshots/06-promo-voiced.mp4)（40 秒，开场即展示异动雷达）。

**一 · 盘中实时异动（首屏）** — 选中科创50 后：顶部「9次异动」红标、异动详情条（最近 10:44 · 5.02 亿 · 20 日同窗 13.2× · z=4.32 · 领涨科创50ETF易方达 · 多宽基同窗放量 10:41–10:49）、分钟图 9 根红柱红点全天留存，盘中一眼看到资金异动。

![盘中实时异动首屏：科创50 9 次异动红标、异动详情条与分钟图红柱留存（2026-12-15）](docs/screenshots/01-overview.jpg)

**二 · 盘中分钟观测** — 20 只宽基 ETF 分钟成交额与上证分时、当日累计成交额对照，放量案例日与常态日的 15 分钟量能均值比较，以及 20 只宽基当日成交额、占比与涨跌幅榜（红涨绿跌）。

![盘中分钟观测：分钟成交额与上证分时、累计曲线、15 分钟量能对照及 20 只宽基成交涨跌榜](docs/screenshots/02-minute-detail.jpg)

**三 · ETF 托底信号** — 57 个历史托底日（单日申赎净流入 > 100 亿）与近期交易日的成交额、净流入对照，虚线即最新值水平线。

![ETF 托底信号：57 个历史百亿净流入托底日与近期交易日成交额、申赎净流入水平线对照](docs/screenshots/03-support-signals.jpg)

**四 · 日度资金全景** — 2023-10 以来日度成交额 / 申赎净流入序列、全市场 12 类宽基 ETF 堆积图与累计净流入曲线，以及最近一个月分类净流入热力表（红=净申购、绿=净赎回）。

![日度资金全景：2023-10 以来日度成交与申赎序列、12 类宽基 ETF 堆积图及近一月净流入热力表](docs/screenshots/04-daily-panorama.jpg)

<details>
<summary>如何重新生成这些截图</summary>

1. 运行 `python app.py` 启动本地服务（默认 `http://127.0.0.1:8000`）。
2. 用无头浏览器打开并**逐段滚动到底**触发全部 ECharts 懒渲染，再截整页长图（1440 宽）：
   `chrome --headless=new --disable-gpu --hide-scrollbars --window-size=1440,920 --virtual-time-budget=18000 --screenshot=/tmp/full.png http://127.0.0.1:8000/`
   注意：不滚动直接整页截图会出现图表空白。
3. 首屏图先点选异动最多的宽基卡（如科创50）再截 0–880；其余按 y 区间 `1035–2550 / 2900–4060 / 4050–5480` 裁剪，等比缩至 1200 宽、转 JPEG（quality 90），覆盖 `docs/screenshots/01`–`04`。
4. GIF：依次调用页面的 `window.__efSelectTheme('all'|'hs300'|'zz500'|'zz1000'|'kc50')` 截首屏帧，PIL 合成循环动图 `05-anomaly-live.gif`。
5. 演示视频：`scripts/etf_promo/` 下改开场钩子后 `build_etf_promo_ui.py --bundle <裸bundle>` → CEF 逐帧 → `voice_board.py vo && build`，成片存 `docs/screenshots/06-promo-voiced.mp4`。

</details>

---

## 设计取舍

- **零外部依赖，clone 即跑**：仅 Flask + requests，无数据库 / Redis / 账号体系，部署与维护成本接近零。
- **离线种子兜底**：`etf_flow/data/etf_flow_seed.json`（64 KB）随仓库分发，上游接口不可用时依然可以正常出图。
- **多源互为兜底**：东方财富、腾讯、新浪三路公开行情互备，整片失败自动熔断 5 分钟，降低被限流或反爬的风险。
- **请求合并 + 服务端缓存**：前端装载器在 `fetch` 层把每轮 22 个 `/api/kline`、`/api/hq` 请求合并为单个 `/v1/etf_flow/bundle`，服务端按盘中 60 秒 / 盘外 300 秒缓存，访客再多上游也只被打一轮。
- **前后端解耦**：渲染脚本只依赖标准 island 数据结构，通过 `ETF_BOARD_ORIGIN` 接入自定义历史数据源时无需修改前端代码。

## 架构与目录

| 层 | 位置 | 说明 |
| --- | --- | --- |
| 页面 | `templates/index.html` | 静态 HTML |
| 前端 | `static/js/*`、`static/css/*`、ECharts | 装载器 + 渲染 + 增强脚本，本地 ECharts |
| API | `app.py` | 纯 Flask blueprint，内置零依赖限流 |
| 数据层 | `etf_flow/{board_data,cache,cum,themes}.py` | 纯 Python，仅依赖 requests + 标准库（含分宽基对数正态异动引擎） |
| 种子 | `etf_flow/data/etf_flow_seed.json` | 离线历史快照 |

## 如何结合融资流向看

融资净买入与 ETF 申赎净流入是两个互补视角：前者反映杠杆资金，后者可用于辅助观察与推断机构及国家队配置动向（并非已披露的持仓明细）。两者都按 T+1 披露——盘中看二级市场成交额脉冲，方向性的申赎与融资数据次一交易日才齐备。

> **本项目目前没有融资净买入图表**，以下仅为口径说明与扩展方向，可自行接入数据后对照观察。

- 指标口径：A 股融资净买入额（亿元）= 全市场融资净买入，T+1 披露；红=净买入、绿=净偿还，可叠加上证综指；日 / 周 / 月为区间合计。
- 数据来源：东方财富数据中心全市场融资融券汇总（`RPTA_RZRQ_LSHJ`），按交易所 T+1 节奏披露。
- 对照用法：可观察 ETF 申赎方向与融资净买入是否一致——同向时增量资金来源较为集中，背离时反映不同资金之间存在分歧。此处仅做辅助观察与数据对照，不代表因果，也不构成投资判断。

## 快速开始

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py
# 浏览器打开 http://127.0.0.1:8000
```

Docker：

```bash
docker build -t etf-flow-board .
docker run --rm -p 8000:8000 etf-flow-board
```

可选配置见 `.env.example`（`cp .env.example .env`）。常用：

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `PORT` / `HOST` | `8000` / `127.0.0.1` | 监听地址；Docker 内已由 gunicorn 绑定 `0.0.0.0` |
| `ETF_BOARD_ORIGIN` | 空 | 接入自己的历史看板（需提供 `/data.js`、`/api/kline`、`/api/hq`） |
| `ETF_RATE_LIMIT_PER_MIN` | `120` | 每 IP 每分钟 `/v1/` 请求上限，`0` 关闭 |
| `ETF_TRUST_ENV` | `0` | 需要走系统代理时设 `1` |
| `ETF_CUM_CACHE` / `ETF_BUNDLE_CACHE` | 系统临时目录 | 缓存落盘位置 |

## 接口

| 路径 | 用途 |
| --- | --- |
| `/` | 页面 |
| `/v1/etf_flow/board` | 历史 island（initData / cmpData / dailyData / typData / broadData / cumData …） |
| `/v1/etf_flow/bundle` | 21 个标的当日分钟线 + 实时快照，一次打包 |
| `/v1/etf_flow/minute` | 盘中分钟观测的备用口径（页面本身不用） |
| `/v1/etf_flow/seed` | 扁平化种子数据，二次开发用 |
| `/v1/etf_flow/diag` | 缓存新鲜度、缺数标的、数据源熔断状态 |
| `/healthz` | 探活 |

响应统一为 `{"code": 20000, "message": "success", "data": ...}`。

## 数据与限流

- **历史净流入 / 份额序列**：仓库内 `etf_flow/data/etf_flow_seed.json` 快照（737 个交易日、20 只 ETF、12 类宽基）。它是静态的，需要长期跟踪请自己定期重建，或通过 `ETF_BOARD_ORIGIN` 接一个同构数据源。走种子兜底时 `islands_from_seed()` 会补齐 `colors` / `totalCum`，否则 12 类堆积图与最近一月表格会因渲染脚本读不到字段而空白。
- **实时行情**：东方财富 `trends2` / `ulist.np`，腾讯 `minute/query` / `qt.gtimg.cn`，新浪 K 线 / `hq.sinajs.cn` 三路互为兜底；整片失败会熔断 5 分钟，避免把出口 IP 打进反爬。
- **缓存**：服务端 `BundleCache` 盘中 60 秒（带按进程固定的 0–9 秒抖动）、盘外 300 秒，落盘保留最后一帧。**无论多少访客同时刷新，上游每分钟最多被打一轮**——这是公开部署能活下来的关键。
- **口径**：柱状图为每分钟二级市场成交额加总；净流入为申赎口径（当日份额变动 × 单位净值）；放量案例日为单日净流入 > 100 亿元。

> **免责声明**：本项目仅基于第三方公开行情与历史申赎数据提供辅助观察与推断视角，不代表已验证的国家队真实持仓，仅供研究参考，不构成任何投资建议。公开部署前请自行评估各数据源的服务条款与调用频率，并在页面保留免责声明。

## 部署建议

- **个人 / 小流量**：`docker run` + 反代 + HTTPS，单 worker 即可（缓存是进程内的，多 worker 会各打一轮上游）。
- **多人共用**：前置网关做全局限流；如需多实例，把 `BundleCache` 的落盘换成 Redis 或共享卷，别让每台机器各自拉 21 只标的。
- **纯静态托管（GitHub Pages / OSS / Cloudflare Pages）**：`python scripts/make_snapshot.py /tmp/snapshot.html` 会把当前一帧数据、ECharts、CSS/JS 全部内联成一个 HTML（约 1.4 MB），双击即可看，直接丢到任意静态托管。装载器把 fetch 改为读取内联数据。**快照不会自动刷新**，只适合演示与分享。

## 如何自部署 / 二次开发

- 自部署：见上文「快速开始」「部署建议」，Docker 或 gunicorn 均可。
- 更新历史数据：重建并替换 `etf_flow/data/etf_flow_seed.json`，或设置 `ETF_BOARD_ORIGIN` 接入同构数据源（需提供 `/data.js`、`/api/kline`、`/api/hq`）。
- 扩展指标（如融资净买入）：在 `etf_flow/` 下新增取数模块，由 `app.py` 暴露新的 `/v1/` 接口，再在 `static/js/` 增加对应图表。
- 调整 ETF 篮子：修改 `etf_flow/board_data.py` 中的标的列表与种子数据。

## 开源与合规说明

- 无埋点、无账号体系，默认不依赖任何外部私有服务。
- 离线历史快照随仓库分发（页面会自动标注快照截止日期），长期跟踪时请定期更新 `etf_flow/data/etf_flow_seed.json`。
- 代码采用 MIT 协议开源（见 `LICENSE`），前端内嵌的 Apache ECharts 遵循 Apache-2.0 协议。
- 仅供数据研究与辅助观察，不代表已验证的国家队持仓，也不构成投资建议。

## 目录

```
app.py                     Flask 入口与 5 个 API
etf_flow/
  board_data.py            多源行情取数 + 熔断 + island 解析
  cache.py                 单飞 / TTL / 落盘 / 旧帧回吐
  cum.py                   自建上一交易日与近 20 日均值曲线（含分宽基 5 分钟对数正态基线）
  themes.py                7 大宽基盘中观测、对数正态放量异动与同窗共振引擎
  data/etf_flow_seed.json  离线历史快照
static/                    CSS / JS / ECharts
templates/index.html       静态页面
scripts/make_snapshot.py   单文件静态快照生成（含一帧数据）
docs/screenshots/          README 展示素材（4 张截图 + 1 张异动 GIF + 1 段演示视频）
Dockerfile / requirements.txt / .env.example / LICENSE
```
