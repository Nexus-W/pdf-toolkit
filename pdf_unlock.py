# -*- coding: utf-8 -*-
"""
PDF 批量解密：用同一个密码解开所有 PDF，另存为不带密码的副本。

用法：
  方式一：双击「解密.bat」，按提示粘贴文件或文件夹路径（也可以直接把文件拖进窗口）
  方式二：命令行 python pdf_unlock.py "D:\某个文件.pdf"
  方式三：命令行 python pdf_unlock.py "D:\某个文件夹"

输出：
  单个文件 → 同目录下生成「原名_unlocked.pdf」
  文件夹   → 文件夹里生成「输出」子目录，保持原来的结构
"""
from pathlib import Path
from getpass import getpass
import logging
import sys

# pypdf 遇到索引表损坏的 PDF 会刷大量 "Ignoring wrong pointing object" 警告，
# 那是它在自动修复，不影响结果，但会把进度刷没。这里只保留真正的错误。
logging.getLogger("pypdf").setLevel(logging.ERROR)

# ==================== 配置区 ====================
PASSWORD = ""
OUT_SUBDIR = "输出"         # 文件夹模式下，结果放在这个子目录里
SUFFIX = "_unlocked"       # 单文件模式下，输出文件名加的后缀
# ==============================================

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def collect(target: Path):
    """返回 (pdf 列表, 是否单文件, 输出根目录)"""
    if target.is_file():
        if target.suffix.lower() != ".pdf":
            return [], True, target.parent
        return [target], True, target.parent

    if target.is_dir():
        out_root = target / OUT_SUBDIR
        files = [
            f for f in target.rglob("*")
            if f.is_file() and f.suffix.lower() == ".pdf"
            and OUT_SUBDIR not in f.relative_to(target).parts
        ]
        return sorted(files), False, out_root

    return [], False, target.parent


def unique_path(p: Path) -> Path:
    """输出文件重名时自动加序号，不覆盖已有文件"""
    if not p.exists():
        return p
    n = 2
    while True:
        cand = p.with_name(f"{p.stem}_{n}{p.suffix}")
        if not cand.exists():
            return cand
        n += 1


def unlock_one(src: Path, dst: Path, password: str):
    from pypdf import PdfReader, PdfWriter

    try:
        reader = PdfReader(str(src))
    except Exception as e:
        return False, f"打不开：{e}"

    had_password = reader.is_encrypted
    if had_password:
        if not password:
            return False, "这个文件有密码，但没有提供有效密码，已跳过"
        try:
            ok = reader.decrypt(password)
        except Exception as e:
            return False, f"解密出错：{e}"
        if not ok:
            return False, "密码不对"
        try:
            total = len(reader.pages)
        except Exception as e:
            return False, f"解密后仍读不到内容：{e}"
    else:
        total = len(reader.pages)

    if total == 0:
        return False, "文件里没有页面"

    writer = PdfWriter()
    try:
        writer.append(reader)
    except Exception:
        for page in reader.pages:
            writer.add_page(page)

    try:
        if reader.metadata:
            writer.add_metadata(
                {k: v for k, v in reader.metadata.items() if isinstance(v, str)}
            )
    except Exception:
        pass

    dst.parent.mkdir(parents=True, exist_ok=True)
    dst = unique_path(dst)
    try:
        with open(dst, "wb") as f:
            writer.write(f)
    except Exception as e:
        return False, f"写入失败：{e}"

    note = "已解密" if had_password else "本来就没有密码，已复制一份"
    return True, f"{total} 页，{note} → {dst.name}"


def detect_encrypted(files):
    """挑出真正带打开密码的文件（只读结构，不解密，很快）"""
    from pypdf import PdfReader
    out = []
    for f in files:
        try:
            if PdfReader(str(f)).is_encrypted:
                out.append(f)
        except Exception:
            pass
    return out


def normalize_password(pw: str) -> str:
    """把全角 ASCII（０-９、Ａ-Ｚ、：等）转成半角。
    中文输入法下打数字很容易出全角，看起来一样但字节不同。"""
    out = []
    for ch in pw:
        code = ord(ch)
        if 0xFF01 <= code <= 0xFF5E:
            out.append(chr(code - 0xFEE0))
        elif code == 0x3000:
            out.append(" ")
        else:
            out.append(ch)
    return "".join(out)


def ask_password(sample):
    """交互询问密码，并用第一个加密文件当场验证，最多试 3 次。
       每次输入会先按原样验证，再尝试全角转半角。"""
    from pypdf import PdfReader
    for _ in range(3):
        if sys.stdin and sys.stdin.isatty():
            print("请输入打开密码（输入时不会显示，输完回车；建议切到英文输入法）：", end="", flush=True)
            try:
                pw = getpass("")
            except Exception:
                pw = input("请输入打开密码：")
        else:
            pw = input("请输入打开密码（建议用英文输入法）：")
        if not pw:
            return None

        # 原样先试，再试全角转半角
        candidates = [pw]
        alt = normalize_password(pw)
        if alt != pw:
            candidates.append(alt)

        for cand in candidates:
            try:
                probe = PdfReader(str(sample))
                if probe.decrypt(cand):
                    if cand != pw:
                        print("（检测到全角字符，已自动转成半角）")
                    print("密码正确\n")
                    return cand
            except Exception as e:
                print(f"验证时出错：{e}")
                return cand

        hint = "（已尝试全角转半角）" if alt != pw else ""
        print(f"密码不对{hint}，请重试（本次收到 {len(pw)} 个字符）")
    return None


def resolve_password(files):
    """优先用配置里的 PASSWORD；没配且存在加密文件时，交互询问"""
    if PASSWORD:
        return PASSWORD
    encrypted = detect_encrypted(files)
    if not encrypted:
        return ""
    print(f"\n检测到 {len(encrypted)} 个文件需要密码（共 {len(files)} 个）")
    pw = ask_password(encrypted[0])
    if pw is None:
        print("[提示] 未提供有效密码，加密的文件会被跳过")
        return ""
    return pw


def main():
    # 有参数就用参数，没有就交互输入
    if len(sys.argv) > 1:
        raw = " ".join(sys.argv[1:])
    else:
        print("PDF 批量解密")
        print("-" * 48)
        try:
            raw = input("请输入 PDF 文件或文件夹路径（可直接拖进来）：")
        except EOFError:
            print("\n[提示] 没有输入内容，已退出")
            return 1

    raw = raw.strip().strip('"').strip("'")
    if not raw:
        print("[错误] 没有输入路径")
        return 1

    target = Path(raw)
    if not target.exists():
        print(f"[错误] 路径不存在：{target}")
        return 1

    files, single, out_root = collect(target)
    if not files:
        print(f"[提示] 没有找到 PDF 文件：{target}")
        return 1

    password = resolve_password(files)

    print(f"\n输入：{target}")
    print(f"模式：{'单个文件' if single else '文件夹（含子文件夹）'}")
    print(f"密码：{'（空）' if not password else '已设置'}")
    print(f"共 {len(files)} 个 PDF\n" + "-" * 56)

    ok_count, failed = 0, []

    for i, src in enumerate(files, 1):
        if single:
            dst = src.parent / f"{src.stem}{SUFFIX}{src.suffix}"
        else:
            dst = out_root / src.relative_to(target)

        ok, msg = unlock_one(src, dst, password)
        name = src.name if single else str(src.relative_to(target))
        print(f"[{i:>2}/{len(files)}] {'OK  ' if ok else '跳过'} {name}  |  {msg}")
        if ok:
            ok_count += 1
        else:
            failed.append((name, msg))

    print("-" * 56)
    print(f"完成：成功 {ok_count} 个，跳过 {len(failed)} 个")
    if failed:
        print("\n未处理：")
        for name, why in failed:
            print(f"  - {name}：{why}")
    if not single and ok_count:
        print(f"\n结果在：{out_root}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n已中断")
        sys.exit(1)
