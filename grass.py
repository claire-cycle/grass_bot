import asyncio
import base64
import os
import random
import json
import string
import time
import uuid
from datetime import datetime, timezone

import aiohttp
import websockets
from aiohttp import WSMsgType
from colorama import Fore, Style
from cryptography.fernet import Fernet
from better_proxy import Proxy

green = Fore.LIGHTGREEN_EX
red = Fore.LIGHTRED_EX
magenta = Fore.LIGHTMAGENTA_EX
white = Fore.LIGHTWHITE_EX
black = Fore.LIGHTBLACK_EX
reset = Style.RESET_ALL
yellow = Fore.LIGHTYELLOW_EX


def log(message):
    now = datetime.now(tz=timezone.utc).isoformat(" ").split(".")[0]
    print(f"{black}[{now}] {reset}{message}{reset}")


def WebsocketClosedException(Exception):
    pass


async def chink_in(browserId, userId, userAgent, proxy):
    # 替换proxy中socks5为http
    proxy = proxy.replace("socks5://", "http://")
    log(f"Chinking in: {proxy}")
    max_try = 3
    try_count = 0
    while try_count < max_try:
        try:
            log(f"{magenta}正在进行checkin........")
            url = "https://director.getgrass.io/checkin"
            headers = {
                "accept": "*/*",
                "accept-language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
                "content-type": "application/json",
                "sec-fetch-dest": "empty",
                "sec-fetch-mode": "cors",
                "sec-fetch-site": "none",
                "sec-fetch-storage-access": "active",
                'User-Agent': userAgent
            }
            data = {
                "browserId": browserId,
                "userId": userId,
                "version": "5.1.1",
                "extensionId": "lkbnfiajjmbhnfledhphioinpickokdi",
                "userAgent": userAgent,
                "deviceType": "extension"
            }
            async with aiohttp.ClientSession() as session:
                async with session.request('POST', url, headers=headers, data=json.dumps(data),
                                           proxy=proxy) as response:
                    res = await response.text()
                    res = json.loads(res)
                    url_ip = res['destinations'][0]
                    token = res['token']
                    return f'wss://{url_ip}/?token={token}'
        except Exception as e:
            await asyncio.sleep(120)
            log(f"{red}checkin失败,正在重试。。。。。。")
            try_count += 1
    return None


async def check_proxy(proxy):
    try:
        async with aiohttp.ClientSession() as session:
            async with session.request('Get', "http://httpbin.org/ip",
                                       proxy=proxy) as response:
                if response.status == 200:
                    return True
                else:
                    log(f"代理 {proxy} 无效")
                    return False
    except Exception as e:
        log(str(e))
        return False


async def connect_to_wss(queue, ip_user, ip_password, ip_supplier, user_id, NODE_TYPE):
    while True:
        while True:
            ip_session = ''.join(random.choices(string.digits + string.ascii_letters, k=12))
            if ip_supplier == "abcproxy":
                socks5_proxy = f"http://{ip_user}-zone-bwc-session-{ip_session}-sessTime-120:{ip_password}@4904d5e899cf60a7.abcproxy.vip:4950"
            elif ip_supplier == "nstproxy":
                socks5_proxy = f"http://{ip_user}-residential-country_ANY-sense_social-r_120m-{ip_session}:{ip_password}@gate.nstproxy.io:24125"
            elif ip_supplier == "other":
                socks5_proxy = f"http://{ip_user}-zone-moon-region-SG-session-{ip_session}-sessTime-120:{ip_password}@119.28.109.53:5000"
            else:
                log("ip供应商不支持请联系管理员添加")
                return None
            proxy = Proxy.from_str(socks5_proxy).as_url
            if await check_proxy(proxy):
                break
        state = {
            'user_id': user_id,
            'coro_id': socks5_proxy,
            'value': "连接中",
            'timestamp': time.time()  # 时间戳
        }
        await queue.put(state)
        await asyncio.sleep(1)
        browser_id = str(uuid.uuid3(uuid.NAMESPACE_DNS, socks5_proxy))
        with open('fake_useragent.json', 'r') as f:
            fake_user_agent = json.load(f)
        num = random.randint(0, 984)
        user_agent_string = fake_user_agent["randomize"].get(str(num))
        user_agent_list = fake_user_agent["browsers"][user_agent_string]
        user_agent = random.choice(user_agent_list)
        uri = await chink_in(browser_id, user_id, user_agent, proxy)
        if uri is None:
            state = {
                'user_id': user_id,
                'coro_id': socks5_proxy,
                'value': "连接失败",
                'timestamp': time.time()  # 时间戳
            }
            await queue.put(state)
            continue
        log(f"{green}正在连接到{uri}")
        random_bytes = os.urandom(16)
        sec_websocket_key = base64.b64encode(random_bytes).decode('utf-8')
        headers = {
            'Pragma': 'no-cache',
            'Origin': 'chrome-extension://lkbnfiajjmbhnfledhphioinpickokdi',
            'Accept-Language': 'en-US,en;q=0.9',
            'Sec-WebSocket-Key': sec_websocket_key,
            'User-Agent': user_agent,
            'Upgrade': 'websocket',
            'Cache-Control': 'no-cache',
            'Connection': 'Upgrade',
            'Sec-WebSocket-Version': '13',
            'Sec-WebSocket-Extensions': 'permessage-deflate; client_max_window_bits',
        }
        log(f"{green}{user_id}:{socks5_proxy}开始链接")
        max_retries_ssl = 10
        content_ssl = 0
        while content_ssl < max_retries_ssl:
            try:
                async with aiohttp.ClientSession(trust_env=True, connector=aiohttp.TCPConnector(ssl=False)) as session:
                    async with session.ws_connect(uri, headers=headers, proxy=proxy) as websocket:
                        async def receive_message():
                            msg = await websocket.receive()
                            if msg.type == WSMsgType.CLOSED:
                                raise WebsocketClosedException(f"Websocket closed: {msg}")
                            return json.loads(msg.data)

                        async def get_connection_id():
                            msg = await receive_message()
                            return msg['id']

                        async def send_message(message):
                            await websocket.send_str(message)

                        async def send_ping():
                            message = json.dumps(
                                {"id": str(uuid.uuid4()), "version": "1.0.0", "action": "PING", "data": {}}
                            )
                            await send_message(message)

                        async def send_pong():
                            connection_id = await get_connection_id()
                            message = json.dumps(
                                {"id": connection_id, "origin_action": "PONG"}
                            )
                            await send_message(message)

                        async def auth(_browser_id, _user_id):
                            connection_id = await get_connection_id()
                            message = {
                                "id": connection_id,
                                "origin_action": "AUTH",
                                "result": {
                                    "browser_id": _browser_id,
                                    "user_id": _user_id,
                                    "user_agent": user_agent,
                                    "timestamp": int(time.time()),
                                    "device_type": "extension",
                                    "version": "4.26.2",
                                    "extension_id": "ilehaonighjijnmpnagapkhpcdbhclfg"
                                }
                            }
                            if NODE_TYPE == "1_25x":
                                message['result'].update({
                                    "extension_id": "lkbnfiajjmbhnfledhphioinpickokdi",
                                })
                            elif NODE_TYPE == "2x":
                                message['result'].update({
                                    "device_type": "desktop",
                                    "version": "4.28.2",
                                })
                                message['result'].pop("extension_id")
                            await send_message(json.dumps(message))

                        async def build_http_request(request_data):
                            method = request_data['method']
                            url = request_data['url']
                            headers = request_data['headers']
                            body = request_data.get("body")  # there may be no body

                            if body:
                                body = base64.b64decode(
                                    body)  # this will probably be in json format when decoded but i dont think there is a need to turn it to a json

                            try:
                                response = await session.request(method, url, headers=headers, data=body, proxy=proxy)

                                if response:
                                    response.raise_for_status()
                                    response_headers_raw = response.headers.items()
                                    response_headers = dict(response_headers_raw)
                                    response_body = await response.read()
                                    status_reason = response.reason
                                    status_code = response.status
                                    encoded_body = base64.b64encode(response_body)
                                    encoded_body_as_str = encoded_body.decode('utf-8')
                                    return {
                                        "body": encoded_body_as_str,
                                        "headers": response_headers,
                                        "status": status_code,
                                        "status_text": status_reason,
                                        "url": url
                                    }
                            except Exception:
                                # return this if anything happened
                                return {}  # return an empty string if we have issues running the request

                        retry_count = 0
                        max_retries = 5
                        while retry_count < max_retries:
                            try:
                                # 发送节点信息
                                # await auth(browser_id, user_id)
                                # 接收服务器响应
                                data = await receive_message()
                                if data['action'] == 'HTTP_REQUEST':
                                    result = await build_http_request(data['data'])
                                    if result:
                                        message = json.dumps(
                                            {
                                                "id": data["id"],
                                                "origin_action": "HTTP_REQUEST",
                                                "result": result
                                            }
                                        )
                                        await send_message(message)
                                        log(f"{green}{user_id}:更新节点状态成功")
                                    else:
                                        retry_count += 1
                                        await asyncio.sleep(120)
                                        break
                                while True:
                                    log(f"{yellow}{user_id}:使用{socks5_proxy}在线中...")
                                    await send_ping()
                                    await send_pong()
                                    state.update({'value': "挖矿中", 'timestamp': time.time()})
                                    await queue.put(state)
                                    await asyncio.sleep(random.randint(119, 120))
                                    # 清空内部部循环计次
                                    retry_count = 0
                                    # 清空外部循环计次
                                    content_ssl = 0
                            except WebsocketClosedException as e:
                                log(f"{yellow}{user_id}:使用ip{proxy}websocket自动关闭")
                                state.update({'value': "断线重连中", 'timestamp': time.time()})
                                await queue.put(state)
                                await asyncio.sleep(120)
                                retry_count += 1
                        log(f"{yellow}{user_id}:使用ip{proxy}重新连接")
            except Exception as e:
                content_ssl += 1
                state.update({'value': "断线重连中", 'timestamp': time.time()})
                await queue.put(state)
                await asyncio.sleep(120)
                log(f"{yellow}ip{proxy}连接中")
                break




async def main():
    port = input("请输入端口号（默认8765，不多开请直接回车）：")
    if port == "":
        port = 8765
    else:
        port = int(port)
    with open('config_dev.json', 'r') as f:
        config = json.load(f)
    ip_user = config['ip_user']
    ip_password = config['ip_password']
    ip_supplier = config['ip_supplier']
    queue = asyncio.Queue()
    tasks = []
    user_datas = open("userid.txt", "r", encoding="utf-8").read().splitlines()
    if len(user_datas) <= 0:
        log(f"{red}Error : {white}请在userid.txt中配置用户信息")
        exit()
    a = 0
    for user_data in user_datas:
        userid = user_data.split(":")[0]
        num = int(user_data.split(":")[1])
        for i in range(a, a + num):
            tasks.append(asyncio.ensure_future(connect_to_wss(queue, ip_user, ip_password, ip_supplier, userid, "1_25x")))
        a += num
    server = await websockets.serve(lambda ws, path: websocket_handler(ws, path, queue), "localhost", port)
    print(f"WebSocket server running on ws://localhost:{port}")

    # 等待 WebSocket 服务器关闭
    await server.wait_closed()
    await asyncio.gather(*tasks)


async def websocket_handler(websocket, path, queue):
    try:
        while True:
            # 从队列中取出一个状态
            state = await queue.get()
            # 将状态转换为 JSON 并发送给前端
            await websocket.send(json.dumps(state))
            queue.task_done()  # 标记任务完成
    except websockets.exceptions.ConnectionClosed:
        pass


if __name__ == '__main__':
    asyncio.run(main())
 
