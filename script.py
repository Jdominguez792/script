#!/usr/bin/env python3

import argparse
import datetime
import os
import socket
import subprocess
import tarfile
from pathlib import Path
import shutil


HOME = Path.home()
REPORT_DIR = HOME / "sys_reports"
BACKUP_DIR = HOME / "sys_backups"


def run_command(cmd: list[str]) -> str:
    """Run a shell command and return stdout as text, or an error string."""
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True)
        return out.strip()
    except Exception as e:
        return f"ERROR running {' '.join(cmd)}: {e}"


def generate_system_report() -> Path:
    """Create a system report text file and return its path."""
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    report_path = REPORT_DIR / f"system_report-{timestamp}.txt"

    hostname = socket.gethostname()
    now = datetime.datetime.now().isoformat(sep=" ", timespec="seconds")

    # Uptime, users, memory, disk, IPs using common Linux tools
    uptime = run_command(["uptime", "-p"])
    who = run_command(["who"])
    mem = run_command(["free", "-h"])
    ip_addr = run_command(["hostname", "-I"])
    # Disk usage for root filesystem
    total, used, free = shutil.disk_usage("/")

    with report_path.open("w") as f:
        f.write(f"System Report - {now}\n")
        f.write("=" * 60 + "\n\n")
        f.write(f"Hostname : {hostname}\n")
        f.write(f"IP Addr  : {ip_addr}\n")
        f.write(f"Uptime   : {uptime}\n\n")

        f.write("Disk usage for '/':\n")
        f.write(f"  Total: {total // (1024**3)} GiB\n")
        f.write(f"  Used : {used // (1024**3)} GiB\n")
        f.write(f"  Free : {free // (1024**3)} GiB\n\n")

        f.write("Memory (free -h):\n")
        f.write(mem + "\n\n")

        f.write("Logged in users (who):\n")
        f.write(who + "\n")

    return report_path


def create_backup(src_dir: Path) -> Path:
    """Create a tar.gz backup of src_dir in BACKUP_DIR and return archive path."""
    if not src_dir.is_dir():
        raise ValueError(f"{src_dir} is not a directory")

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    archive_name = f"{src_dir.name}-{timestamp}.tar.gz"
    archive_path = BACKUP_DIR / archive_name

    with tarfile.open(archive_path, "w:gz") as tar:
        tar.add(src_dir, arcname=src_dir.name)

    return archive_path


def restore_backup(archive_path: Path, target_dir: Path) -> None:
    """Extract a backup archive into target_dir."""
    if not archive_path.is_file():
        raise ValueError(f"{archive_path} does not exist or is not a file")

    target_dir.mkdir(parents=True, exist_ok=True)

    with tarfile.open(archive_path, "r:gz") as tar:
        tar.extractall(path=target_dir)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a system report and optionally backup/restore directories."
    )
    parser.add_argument(
        "--backup",
        metavar="DIR",
        type=str,
        help="Directory to back up (creates a .tar.gz in ~/sys_backups)",
    )
    parser.add_argument(
        "--restore",
        metavar="ARCHIVE",
        type=str,
        help="Path to a .tar.gz archive to restore",
    )
    parser.add_argument(
        "--target",
        metavar="DIR",
        type=str,
        help="Target directory to restore into (used with --restore)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # Always generate a system report
    report_path = generate_system_report()
    print(f"[+] System report written to: {report_path}")

    # Optional backup
    if args.backup:
        src = Path(args.backup).expanduser()
        try:
            archive = create_backup(src)
            print(f"[+] Backup created: {archive}")
        except Exception as e:
            print(f"[!] Backup failed: {e}")

    # Optional restore
    if args.restore:
        if not args.target:
            print("[!] --restore requires --target DIR")
        else:
            archive = Path(args.restore).expanduser()
            target = Path(args.target).expanduser()
            try:
                restore_backup(archive, target)
                print(f"[+] Restored {archive} into {target}")
            except Exception as e:
                print(f"[!] Restore failed: {e}")


if __name__ == "__main__":
    main()
