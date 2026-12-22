import os
import sys
import zipfile
from pathlib import Path

import httpx

# Windows 上 stdout/stderr 编码跟随系统区域设置（英文系统为 cp1252），
# 中文输出会触发 UnicodeEncodeError（GitHub Actions 的 runner 即如此），这里强制改为 UTF-8
for _stream in (sys.stdout, sys.stderr):
    if _stream is not None and _stream.encoding and _stream.encoding.lower() not in ("utf-8", "utf8"):
        try:
            _stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

REPO = "GyanD/codexffmpeg"

# 需要的构建类型（shared 构建带 avcodec 等 DLL，可供其他程序调用）。
# 注意：只有正式版本（如 9.1、8.1.2）才提供 *-shared 资产，日常 git 构建没有。
PREFERRED_BUILDS = ["full_build-shared"]

TEMPLATE = "inno.iss"    # 原始安装脚本（模板，含 $version / $path 占位符）
OUTPUT = "default.iss"   # 替换占位符后交给 Inno Setup 编译的脚本


def gh_headers() -> dict:
    headers = {"User-Agent": "ffmpeg-installer-build"}
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def pick_asset_url(release: dict) -> str | None:
    """按 PREFERRED_BUILDS 优先级，在 release 资产里找 shared 构建的 zip，返回下载直链"""
    assets = {a["name"]: a["browser_download_url"] for a in release.get("assets", [])}
    for build in PREFERRED_BUILDS:
        name = f"ffmpeg-{release['tag_name']}-{build}.zip"
        if name in assets:
            print(f"使用构建：{name}")
            return assets[name]
    return None


def fail_no_shared(version: str, assets: list) -> None:
    names = "\n".join(a["name"] for a in assets) or "(无资产)"
    raise SystemExit(
        f"版本 {version} 没有 shared 构建（尝试了：{', '.join(PREFERRED_BUILDS)}）。\n"
        f"该版本可用的资产：\n{names}\n"
        "提示：只有正式版本（如 9.1、8.1.2）才提供 shared 构建，日常 git 构建没有。"
    )


def resolve_release() -> tuple[str, str]:
    """返回 (版本号, 下载直链)。版本优先级：命令行参数 > 环境变量 FFMPEG_VERSION > 自动选择"""
    version = None
    if len(sys.argv) > 1:
        version = sys.argv[1].strip()
    elif os.environ.get("FFMPEG_VERSION"):
        version = os.environ["FFMPEG_VERSION"].strip()

    if version:
        # 容错：v9.1 / V9.1 -> 9.1
        if version[:1].lower() == "v":
            version = version[1:]
        resp = httpx.get(
            f"https://api.github.com/repos/{REPO}/releases/tags/{version}",
            headers=gh_headers(),
            follow_redirects=True,
            timeout=15,
        )
        if resp.status_code == 404:
            raise SystemExit(f"版本 {version} 不存在，请到 https://github.com/{REPO}/releases 查看可用版本")
        resp.raise_for_status()
        release = resp.json()
        url = pick_asset_url(release)
        if url is None:
            fail_no_shared(version, release.get("assets", []))
        return version, url

    # 未指定版本：注意 releases/latest 常指向 git 日常构建（没有 shared），
    # 因此从最近的 release 列表里找第一个带 shared 构建的正式版本
    print("未指定版本，自动查找最新带 shared 构建的版本 ...")
    resp = httpx.get(
        f"https://api.github.com/repos/{REPO}/releases",
        params={"per_page": 50},
        headers=gh_headers(),
        follow_redirects=True,
        timeout=15,
    )
    resp.raise_for_status()
    for release in resp.json():
        url = pick_asset_url(release)
        if url:
            print(f"自动选择版本：{release['tag_name']}")
            return release["tag_name"], url
    raise SystemExit("最近 50 个 release 都没有 shared 构建，请手动指定版本号后重试")


def download(url: str) -> None:
    filename = Path(url).name
    if Path(filename).exists():
        print(f"{filename} 已存在，跳过下载")
        return
    print(f"下载 {url} ...")
    with httpx.stream("GET", url, follow_redirects=True) as client:
        client.raise_for_status()
        with open(filename, "wb") as fp:
            for chunk in client.iter_bytes():
                fp.write(chunk)


def write_setup_file(version: str, folder: str) -> None:
    """按字节替换占位符生成 default.iss，不受 inno.iss 文件编码影响"""
    data = Path(TEMPLATE).read_bytes()
    if b"$version" not in data:
        raise SystemExit(f"{TEMPLATE} 中缺少 $version 占位符")
    if b"$path" not in data:
        raise SystemExit(f"{TEMPLATE} 中缺少 $path 占位符")
    data = data.replace(b"$version", version.encode("ascii"))
    data = data.replace(b"$path", folder.encode("ascii"))
    Path(OUTPUT).write_bytes(data)
    print(f"已生成 {OUTPUT}（FFmpeg {version}，源目录 {folder}）")


if __name__ == "__main__":
    version, url = resolve_release()
    folder = Path(url).stem  # 解压出来的目录名，例如 ffmpeg-9.1-full_build-shared

    download(url)

    print(f"解压 {Path(url).name} ...")
    with zipfile.ZipFile(Path(url).name) as fp:
        fp.extractall()

    if not Path(folder).is_dir():
        raise SystemExit(f"解压后未找到目录 {folder}，请检查压缩包内部结构是否变化")

    write_setup_file(version, folder)

    # 把最终使用的版本号回传给 GitHub Actions（用于创建 release 的 tag）
    github_output = os.environ.get("GITHUB_OUTPUT")
    if github_output:
        with open(github_output, "a", encoding="utf-8") as fp:
            fp.write(f"version={version}\n")
