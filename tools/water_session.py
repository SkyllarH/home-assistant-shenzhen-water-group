"""Convert an owner's mitmproxy capture to HA configuration, without printing secrets."""
import argparse
import base64
import importlib.util
import json
import os
from pathlib import Path

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.padding import PKCS7
from mitmproxy import io

spec = importlib.util.spec_from_file_location(
    "water_api", Path(__file__).resolve().parents[1] / "custom_components/shenzhen_water_group/api.py"
)
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


def convert(flows):
    templates = {}
    credentials = None
    paths = {"/api/wechat/op/" + path: name for name, path in api.PATHS.items() if name != "renew"}
    for flow in flows:
        request = getattr(flow, "request", None)
        if request is None or request.pretty_host != "szgk.sz-water.com.cn":
            continue
        name = paths.get(request.path.split("?", 1)[0])
        if name is None:
            continue
        headers = {key: request.headers[key] for key in ("utoken", "openid", "tenantid", "channel")}
        if credentials is not None and headers != credentials:
            # Never merge requests from different login sessions.
            templates = {}
        credentials = headers
        decrypt = Cipher(algorithms.AES(api.key(request.headers["04A52C9F"])), modes.ECB()).decryptor()
        raw = decrypt.update(base64.b64decode(json.loads(request.content), validate=True)) + decrypt.finalize()
        unpad = PKCS7(128).unpadder()
        templates[name] = json.loads(unpad.update(raw) + unpad.finalize())
    missing = sorted(set(paths.values()) - templates.keys())
    if missing:
        raise ValueError("缺少同一登录会话的请求：" + ", ".join(missing))
    return api.configuration(json.dumps({"headers": credentials, "templates": templates}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        with args.capture.open("rb") as source:
            config = convert(io.FlowReader(source).stream())
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as target:
            json.dump(config, target, ensure_ascii=False)
    except FileExistsError:
        parser.exit(1, "输出文件已存在，请选择新路径；不会覆盖。\n")
    except ValueError as error:
        message = str(error) if str(error).startswith("缺少同一登录会话的请求：") else "配置解码或校验失败，请重新抓取本人账户的完整流程。"
        parser.exit(1, message + "\n")
    except Exception:
        parser.exit(1, "转换失败，请检查抓包格式、请求完整性及文件权限；未输出敏感详情。\n")
    print("配置已写入指定文件（权限 0600）。仅粘贴到本人的 HA，完成后删除临时文件。")


if __name__ == "__main__":
    main()
