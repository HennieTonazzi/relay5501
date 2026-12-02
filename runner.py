import json, base64, time, urllib.request, urllib.error, ssl

def send(spec, ctx):
    url = spec["url"]
    method = spec.get("method", "GET").upper()
    headers = dict(spec.get("headers", {}))
    body = spec.get("body")
    if isinstance(body, (dict, list)):
        body = json.dumps(body).encode()
        if not any(k.lower() == "content-type" for k in headers):
            headers["content-type"] = "application/json"
    elif isinstance(body, str):
        body = body.encode()
    out = {"label": spec.get("label", url), "method": method, "url": url}
    r = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        resp = urllib.request.urlopen(r, timeout=45, context=ctx)
        status, hdrs, data = resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        status, hdrs, data = e.code, dict(e.headers), e.read()
    except Exception as e:
        status, hdrs, data = -1, {}, ("ERR " + repr(e)).encode()
    out["status"] = status
    # 只保留有诊断价值的响应头
    keep = {}
    for k, v in hdrs.items():
        if k.lower() in ("content-type", "server", "cf-ray", "x-request-id", "x-runtime",
                         "retry-after", "set-cookie", "vary", "x-cache", "via", "x-amz-cf-id"):
            keep[k] = v
    out["headers"] = keep
    out["body"] = data.decode("utf-8", "replace")[:4000]
    out["body_len"] = len(data)
    return out

def main():
    cfg = json.load(open("request.json"))
    specs = cfg.get("requests") or [cfg]
    delay = float(cfg.get("delay", 2.5))
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    res = []
    for i, s in enumerate(specs):
        if i:
            time.sleep(delay)
        try:
            res.append(send(s, ctx))
        except Exception as e:
            res.append({"label": s.get("label", "?"), "status": -2, "body": repr(e)})
    json.dump({"results": res}, open("response.json", "w"), indent=1, ensure_ascii=False)
    print("done", [r.get("status") for r in res])

main()
