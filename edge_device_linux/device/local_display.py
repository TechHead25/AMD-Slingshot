from __future__ import annotations

from datetime import datetime


class LocalDisplay:
    def print_status(self, mode: str, location: str, pending: int) -> None:
        print("\n[EDGE DEVICE]")
        print(f"Time: {datetime.now().isoformat(timespec='seconds')}")
        print(f"Mode: {mode}")
        print(f"Location: {location}")
        print(f"Buffered Records: {pending}")

    def print_counts(self, counts: dict[str, int]) -> None:
        if not counts:
            print("No detections yet.")
            return
        for pest, count in sorted(counts.items()):
            print(f"{pest}: {count}")

    def show_offline_mode(self) -> None:
        print("[EDGE DEVICE] OFFLINE mode active. Storing telemetry locally.")

    def show_online_mode(self) -> None:
        print("[EDGE DEVICE] ONLINE mode active. Sending realtime telemetry.")
