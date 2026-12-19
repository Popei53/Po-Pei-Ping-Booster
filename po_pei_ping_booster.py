
import tkinter as tk
from tkinter import messagebox
import threading
import queue
import time
import ipaddress
import ctypes
import pydivert


class PoPeiBooster:
    def __init__(self, root):
        self.root = root
        self.root.title("Po Pei Ping Booster")
        self.root.geometry("390x440")
        self.root.configure(bg="#111318")

        self.handle = None
        self.running = False
        self.stop_event = threading.Event()
        self.packets = queue.PriorityQueue()
        self.counter = 0

        tk.Label(
            root, text="PO PEI",
            fg="#55baff", bg="#111318",
            font=("Arial", 27, "bold")
        ).pack(pady=(22, 0))

        tk.Label(
            root, text="PING BOOSTER",
            fg="white", bg="#111318",
            font=("Arial", 13)
        ).pack(pady=5)

        tk.Label(
            root, text="Server IPv4 address",
            fg="white", bg="#111318"
        ).pack(pady=(22, 5))

        self.ip = tk.Entry(
            root, font=("Arial", 14),
            justify="center"
        )
        self.ip.pack(ipadx=20, ipady=7)

        self.delay = tk.IntVar(value=150)

        tk.Label(
            root, text="Delay per direction (ms)",
            fg="white", bg="#111318"
        ).pack(pady=(20, 5))

        tk.Scale(
            root, from_=0, to=500,
            orient="horizontal",
            variable=self.delay,
            bg="#111318", fg="white",
            highlightthickness=0,
            length=280
        ).pack()

        self.status = tk.Label(
            root, text="STATUS: STOPPED",
            fg="#ff7777", bg="#111318",
            font=("Arial", 12, "bold")
        )
        self.status.pack(pady=18)

        self.start_btn = tk.Button(
            root, text="START",
            command=self.start,
            bg="#1679d2", fg="white",
            font=("Arial", 13, "bold"),
            width=20, pady=9
        )
        self.start_btn.pack(pady=5)

        tk.Button(
            root, text="STOP",
            command=self.stop,
            bg="#a83232", fg="white",
            font=("Arial", 12, "bold"),
            width=20, pady=8
        ).pack(pady=5)

        tk.Label(
            root,
            text="Authorized network testing only.",
            fg="#999999", bg="#111318"
        ).pack(pady=18)

    def start(self):
        if self.running:
            return

        if not ctypes.windll.shell32.IsUserAnAdmin():
            messagebox.showerror(
                "Administrator required",
                "Run this application as Administrator."
            )
            return

        try:
            ip = str(
                ipaddress.IPv4Address(
                    self.ip.get().strip()
                )
            )
        except ValueError:
            messagebox.showerror(
                "Invalid IP",
                "Enter a valid IPv4 address."
            )
            return

        if ip == "127.0.0.1":
            messagebox.showerror(
                "Invalid target",
                "Enter the actual server IPv4 address."
            )
            return

        self.stop_event.clear()
        self.packets = queue.PriorityQueue()
        self.counter = 0

        try:
            self.handle = pydivert.WinDivert(
                f"ip and (ip.DstAddr == {ip} or ip.SrcAddr == {ip})"
            )
            self.handle.open()
        except Exception as e:
            messagebox.showerror("WinDivert error", str(e))
            self.handle = None
            return

        self.running = True
        self.status.config(
            text="STATUS: RUNNING",
            fg="#55dd88"
        )
        self.start_btn.config(state="disabled")

        threading.Thread(
            target=self.receive,
            daemon=True
        ).start()

        threading.Thread(
            target=self.send_delayed,
            daemon=True
        ).start()

    def receive(self):
        try:
            while not self.stop_event.is_set():
                packet = self.handle.recv()

                due = (
                    time.monotonic()
                    + self.delay.get() / 1000
                )

                self.counter += 1
                self.packets.put(
                    (due, self.counter, packet)
                )

        except Exception:
            if not self.stop_event.is_set():
                self.root.after(0, self.stop)

    def send_delayed(self):
        try:
            while not self.stop_event.is_set():
                try:
                    due, _, packet = self.packets.get(
                        timeout=0.02
                    )
                except queue.Empty:
                    continue

                wait = due - time.monotonic()

                if wait > 0:
                    time.sleep(wait)

                if not self.stop_event.is_set():
                    self.handle.send(packet)

        except Exception:
            if not self.stop_event.is_set():
                self.root.after(0, self.stop)

    def stop(self):
        self.stop_event.set()
        self.running = False

        if self.handle:
            try:
                self.handle.close()
            except Exception:
                pass

            self.handle = None

        self.status.config(
            text="STATUS: STOPPED",
            fg="#ff7777"
        )
        self.start_btn.config(state="normal")


if __name__ == "__main__":
    root = tk.Tk()
    app = PoPeiBooster(root)
    root.mainloop()
