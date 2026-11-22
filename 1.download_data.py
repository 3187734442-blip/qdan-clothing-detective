# -*- coding: utf-8 -*-
"""
1.download_data.py
功能：按 5 个服装类别抓取彩色图片，保存到 ./data/raw/<类别名>/。
      图源顺序：百度图片 -> 360 图片 -> Bing 图片；多关键词、并发下载、MD5 去重、
      图片完整性校验、最小尺寸过滤，支持断点续爬。
运行：
    python 1.download_data.py                     # 默认每类 180 张
    python 1.download_data.py --per-class 180
    python 1.download_data.py --classes 鞋子 包
"""

import argparse
import hashlib
import io
import json
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
SAVE_ROOT = BASE_DIR / "data" / "raw"

# 类别名 -> 多个搜索关键词（第一轮不够时自动换词继续补）
CLASS_KEYWORDS = {
    "棉服": ["棉服 外套", "棉服 女 冬季"],
    "短袖": ["短袖 T恤", "短袖 上衣", "T恤 男"],
    "衬衫": ["衬衫 上衣", "衬衫 男", "白衬衫 女"],
    "鞋子": ["运动鞋 鞋子", "鞋子", "帆布鞋"],
    "包": ["手提包 女包", "女包", "单肩包"],
}

DEFAULT_PER_CLASS = 180
MAX_CANDIDATES = 900          # 单个关键词最多尝试的候选链接数
BATCH_SIZE = 24               # 每批并发下载数量
WORKERS = 6                   # 并发线程数
FAIL_LIMIT = 96               # 连续失败达到该值则切换图源
MIN_SIDE = 100
TIMEOUT = 8

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}

_local = threading.local()


def log(msg):
    print(msg, flush=True)


def get_session():
    """每个线程独立 Session（requests.Session 非线程安全）。"""
    s = getattr(_local, "session", None)
    if s is None:
        s = requests.Session()
        s.headers.update(HEADERS)
        _local.session = s
    return s


def md5_of_bytes(data):
    return hashlib.md5(data).hexdigest()


def is_valid_image(data):
    try:
        with Image.open(io.BytesIO(data)) as img:
            img.load()
            w, h = img.size
            return min(w, h) >= MIN_SIDE
    except Exception:
        return False


def save_image(data, class_dir, index):
    img = Image.open(io.BytesIO(data))
    if img.mode != "RGB":
        img = img.convert("RGB")
    out_path = class_dir / f"{index:04d}.jpg"
    img.save(out_path, "JPEG", quality=90)
    return out_path


# ---------------------------------------------------------------------------
# 图源 1：百度图片
# ---------------------------------------------------------------------------
def parse_json_loose(text):
    """百度 JSON 偶发非法转义/控制字符，先尝试宽松解析，再转义修复后重试。"""
    try:
        return json.loads(text, strict=False)
    except Exception:
        fixed = re.sub(r'\\(?!["\\/bfnrtu])', r'\\\\', text)
        return json.loads(fixed, strict=False)


def baidu_candidates(keyword, max_count):
    url = "https://image.baidu.com/search/acjson"
    page_size = 30
    for pn in range(0, max_count, page_size):
        params = {
            "tn": "resultjson_com", "logid": "1234567890", "ipn": "rj",
            "ct": "201326592", "is": "", "fp": "result", "fr": "",
            "word": keyword, "queryWord": keyword, "cl": "2", "lm": "-1",
            "ie": "utf-8", "oe": "utf-8", "adpicid": "", "st": "-1",
            "z": "", "ic": "", "hd": "", "latest": "", "copyright": "",
            "s": "", "se": "", "tab": "", "width": "", "height": "",
            "face": "0", "istype": "2", "qc": "", "nc": "1",
            "expermode": "", "nojc": "", "isAsync": "", "pn": pn,
            "rn": page_size, "gsm": "1e",
        }
        try:
            resp = get_session().get(
                url, params=params, timeout=TIMEOUT,
                headers={"Referer": "https://image.baidu.com/"})
            if resp.status_code != 200:
                log(f"    [百度] 第 {pn // page_size + 1} 页状态码 {resp.status_code}")
                return
            data = parse_json_loose(resp.text).get("data", [])
        except Exception as e:
            log(f"    [百度] 第 {pn // page_size + 1} 页解析失败：{e}")
            continue

        got = 0
        for item in data if isinstance(data, list) else []:
            if not isinstance(item, dict):
                continue
            urls = []
            for key in ("objURL", "middleURL", "hoverURL", "thumbURL"):
                if item.get(key):
                    urls.append(item[key])
            for rep in item.get("replaceUrl", []) or []:
                if isinstance(rep, dict) and rep.get("ObjURL"):
                    urls.append(rep["ObjURL"])
            for u in urls:
                if isinstance(u, str) and u.startswith("http"):
                    got += 1
                    yield u
        if got == 0:
            return
        time.sleep(0.3)


# ---------------------------------------------------------------------------
# 图源 2：360 图片
# ---------------------------------------------------------------------------
def so_candidates(keyword, max_count):
    url = "https://image.so.com/j"
    page_size = 30
    for pn in range(0, max_count, page_size):
        params = {"q": keyword, "pn": pn, "rn": page_size}
        try:
            resp = get_session().get(url, params=params, timeout=TIMEOUT,
                                     headers={"Referer": "https://image.so.com/"})
            if resp.status_code != 200:
                log(f"    [360] 第 {pn // page_size + 1} 页状态码 {resp.status_code}")
                return
            items = resp.json().get("list", [])
        except Exception as e:
            log(f"    [360] 第 {pn // page_size + 1} 页请求失败：{e}")
            continue
        if not items:
            return
        for item in items:
            for key in ("img", "thumb"):
                u = item.get(key) if isinstance(item, dict) else None
                if isinstance(u, str) and u.startswith("http"):
                    yield u
        time.sleep(0.3)


# ---------------------------------------------------------------------------
# 图源 3：Bing 图片
# ---------------------------------------------------------------------------
def bing_candidates(keyword, max_count):
    url = "https://www.bing.com/images/async"
    page_size = 35
    for first in range(0, max_count, page_size):
        params = {"q": keyword, "first": first, "count": page_size, "mmasync": "1"}
        try:
            resp = get_session().get(url, params=params, timeout=TIMEOUT,
                                     headers={"Referer": "https://www.bing.com/images/"})
            if resp.status_code != 200:
                log(f"    [Bing] 第 {first // page_size + 1} 页状态码 {resp.status_code}")
                return
            html = resp.text
        except Exception as e:
            log(f"    [Bing] 第 {first // page_size + 1} 页请求失败：{e}")
            continue

        urls = re.findall(r'murl&quot;:&quot;(.*?)&quot;', html)
        urls += re.findall(r'"murl":"(.*?)"', html)
        if not urls:
            return
        for u in urls:
            if u.startswith("http"):
                yield u
        time.sleep(0.3)


def download_one(url, seen_md5):
    try:
        resp = get_session().get(
            url, timeout=TIMEOUT, stream=True,
            headers={"Referer": "https://image.baidu.com/"})
        if resp.status_code != 200:
            return None
        content = resp.content
        if len(content) < 3 * 1024:
            return None
        digest = md5_of_bytes(content)
        if digest in seen_md5:
            return None
        if not is_valid_image(content):
            return None
        seen_md5.add(digest)
        return content
    except Exception:
        return None


def download_batch(urls, seen_md5):
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        return list(ex.map(lambda u: download_one(u, seen_md5), urls))


def save_batch(contents, class_dir, start_index):
    """保存一批图片，返回成功保存的数量。"""
    saved = 0
    for content in contents:
        if content is None:
            continue
        try:
            save_image(content, class_dir, start_index + saved)
            saved += 1
        except Exception:
            continue
    return saved


def crawl_class(class_name, keywords, per_class, seen_md5):
    class_dir = SAVE_ROOT / class_name
    class_dir.mkdir(parents=True, exist_ok=True)
    existing = len(list(class_dir.glob("*.jpg")))
    if existing >= per_class:
        log(f"  [{class_name}] 已有 {existing} 张，跳过")
        return existing

    log(f"  [{class_name}] 目标 {per_class} 张（已有 {existing}），"
        f"关键词：{keywords}")
    saved, idx = existing, existing

    for keyword in keywords:
        if saved >= per_class:
            break
        for source_name, gen in (
            ("百度", baidu_candidates(keyword, MAX_CANDIDATES)),
            ("360", so_candidates(keyword, MAX_CANDIDATES)),
            ("Bing", bing_candidates(keyword, MAX_CANDIDATES)),
        ):
            if saved >= per_class:
                break
            log(f"    [{class_name}] 图源：{source_name}，关键词：{keyword}")
            batch, fails = [], 0
            for url in gen:
                if saved >= per_class:
                    break
                batch.append(url)
                if len(batch) < BATCH_SIZE:
                    continue
                ok = save_batch(download_batch(batch, seen_md5), class_dir, idx)
                idx += ok
                saved += ok
                batch = []
                fails = 0 if ok else fails + BATCH_SIZE
                if saved % 20 < BATCH_SIZE:
                    log(f"    [{class_name}] 已保存 {saved}/{per_class}")
                if fails >= FAIL_LIMIT:
                    log(f"    [{source_name}] 连续失败过多，切换图源/关键词")
                    break
            if batch and saved < per_class:
                ok = save_batch(download_batch(batch, seen_md5), class_dir, idx)
                idx += ok
                saved += ok
            if saved >= per_class:
                log(f"  [{class_name}] 完成，共 {saved} 张（来源：{source_name}）")
                return saved

    log(f"  [{class_name}] 结束，共 {saved} 张")
    return saved


def main():
    parser = argparse.ArgumentParser(description="服装数据集图片爬虫")
    parser.add_argument("--per-class", type=int, default=DEFAULT_PER_CLASS)
    parser.add_argument("--classes", nargs="+", default=None)
    args = parser.parse_args()

    if args.classes:
        unknown = [c for c in args.classes if c not in CLASS_KEYWORDS]
        if unknown:
            log(f"未知类别：{unknown}，可选：{list(CLASS_KEYWORDS.keys())}")
            sys.exit(1)
        targets = {c: CLASS_KEYWORDS[c] for c in args.classes}
    else:
        targets = CLASS_KEYWORDS

    SAVE_ROOT.mkdir(parents=True, exist_ok=True)
    log("=" * 60)
    log("服装图片下载开始")
    log(f"保存目录：{SAVE_ROOT}")
    log(f"类别：{list(targets.keys())}")
    log(f"每类目标：{args.per_class} 张")
    log("=" * 60)

    seen_md5 = set()
    result = {}
    for class_name, keywords in targets.items():
        result[class_name] = crawl_class(class_name, keywords, args.per_class, seen_md5)

    log("=" * 60)
    log("下载结果汇总：")
    total = 0
    for k, v in result.items():
        total += v
        log(f"  {k}: {v} 张")
    log(f"  合计：{total} 张")

    too_few = [k for k, v in result.items() if v < 50]
    if too_few:
        log(f"警告：以下类别图片偏少，可重跑本脚本补爬：{too_few}")
    log("=" * 60)
    log("下一步：python 2.split_dataset.py")


if __name__ == "__main__":
    main()
