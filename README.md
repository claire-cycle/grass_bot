# Grass Mining Script

这是一个基于Python的Grass挖矿脚本，支持多账号、多IP代理的自动化挖矿操作。该脚本使用WebSocket技术实现实时状态更新，并提供了友好的命令行界面。

## 代理供应商注册链接

- ABCProxy: [https://www.abcproxy.com/?code=HK7NWDUB](https://www.abcproxy.com/?code=HK7NWDUB) <mcreference link="https://www.abcproxy.com/?code=HK7NWDUB" index="3">3</mcreference>
- NSTProxy: [https://app.nstproxy.com/register?i=3tOiyf](https://app.nstproxy.com/register?i=3tOiyf) <mcreference link="https://app.nstproxy.com/register?i=3tOiyf" index="1">1</mcreference>

## 功能特点

- 支持多账号同时挖矿
- 支持多种代理供应商（abcproxy、nstproxy等）
- 自动化的代理检测和切换
- 实时状态监控
- 断线自动重连
- WebSocket服务器实时状态推送

## 环境要求

- Python 3.7+
- 依赖包：
  - asyncio
  - aiohttp
  - websockets
  - colorama
  - cryptography
  - better_proxy

## 安装

1. 克隆仓库到本地
2. 安装依赖：
```bash
pip install -r requirements.txt
```

## 配置说明

### 1. config_dev.json

创建`config_dev.json`文件，配置代理信息：

```json
{
    "ip_user": "你的代理用户名",
    "ip_password": "你的代理密码",
    "ip_supplier": "代理供应商" // 支持：abcproxy, nstproxy, other
}
```

### 2. userid.txt

创建`userid.txt`文件，配置用户信息，每行格式为：
```
userId:数量
```
例如：
```
abc123:2
def456:1
```
表示用户abc123开启2个节点，用户def456开启1个节点

### 3. fake_useragent.json

确保项目目录下存在`fake_useragent.json`文件，用于随机生成User-Agent

## 使用方法

1. 完成上述配置文件的设置
2. 运行脚本：
```bash
python grass.py
```
3. 根据提示输入端口号（默认8765）

## 状态说明

脚本运行时会显示以下状态：

- 连接中：正在建立连接
- 挖矿中：正常运行状态
- 断线重连中：连接断开，正在尝试重连
- 连接失败：连接失败，将自动重试

## 注意事项

1. 请确保代理配置正确，且代理服务可用
2. 建议使用稳定的网络环境
3. 如需停止运行，请使用Ctrl+C优雅退出
4. 确保所有配置文件的编码为UTF-8

## 免责声明

本脚本仅供学习交流使用，使用本脚本所产生的任何后果由使用者自行承担。