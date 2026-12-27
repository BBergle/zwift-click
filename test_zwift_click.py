import asyncio
import importlib.machinery
import importlib.util
import pathlib
import unittest

path = str(pathlib.Path(__file__).with_name("zwift-click"))
loader = importlib.machinery.SourceFileLoader("zwift_click", path)
zc = importlib.util.module_from_spec(importlib.util.spec_from_loader("zwift_click", loader))
loader.exec_module(zc)


def v2(bits):
    out = b"\x23\x08"
    while bits > 0x7F:
        out += bytes([bits & 0x7F | 0x80])
        bits >>= 7
    return out + bytes([bits])


class FakeKeyboard(zc.Keyboard):
    def __init__(self):
        self.keymap, self.holders, self.taps, self.tasks = zc.KEYMAP, {}, asyncio.Lock(), set()
        self.sent = []

    def send(self, key, down):
        self.sent.append((key, down))


class Decode(unittest.TestCase):
    def test_v2(self):
        idle = bytes.fromhex("2308ffffffff0f")
        self.assertEqual(zc.decode(zc.V2_RIGHT, idle), set())
        # Packet reported from a real left Click v2 with minus pressed.
        self.assertEqual(zc.decode(zc.V2_LEFT, bytes.fromhex("2308fffdffff0f")), {"minus"})
        self.assertEqual(zc.decode(zc.V2_RIGHT, v2(0xFFFFFFFF & ~0x1020)), {"plus", "b"})
        # The left side may relay the right side's buttons; each side reports only its own.
        self.assertEqual(zc.decode(zc.V2_LEFT, v2(0xFFFFFFFF & ~0x1000)), set())

    def test_v1(self):
        self.assertEqual(zc.decode(zc.V1, bytes.fromhex("3708001001")), {"plus"})
        self.assertEqual(zc.decode(zc.V1, bytes.fromhex("3708011000")), {"minus"})
        self.assertEqual(zc.decode(zc.V1, bytes.fromhex("3708011001")), set())

    def test_other_and_broken_packets(self):
        for packet in ("", "15", "191064", "2308ff", "2308", "23", "230f"):
            self.assertIsNone(zc.decode(zc.V2_RIGHT, bytes.fromhex(packet)), packet)


class Keys(unittest.IsolatedAsyncioTestCase):
    async def test_shift_taps_once_and_steering_holds(self):
        kb = FakeKeyboard()
        c = zc.Controller(None, kb, "/dev", zc.V2_RIGHT, 45)
        for _ in range(3):      # the controller repeats its packets
            c.update({"plus"})
        await asyncio.gather(*kb.tasks)
        c.update({"a"})
        self.assertEqual(kb.sent, [("k", True), ("k", False), ("d", True)])
        c.update(set())
        self.assertEqual(kb.sent[-1], ("d", False))

    async def test_shared_key_released_by_last_holder(self):
        kb = FakeKeyboard()
        kb.press("L", "right")
        kb.press("R", "a")
        kb.release("L", "right")
        self.assertEqual(kb.sent, [("d", True)])
        kb.release("R", "a")
        self.assertEqual(kb.sent, [("d", True), ("d", False)])

    async def test_only_right_v2_restarts(self):
        self.assertEqual([zc.Controller(None, None, "", k, 45).idle_restart
                          for k in (zc.V1, zc.V2_RIGHT, zc.V2_LEFT)], [0, 45, 0])


if __name__ == "__main__":
    unittest.main()
