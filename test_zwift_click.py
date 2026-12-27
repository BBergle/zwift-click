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
        self.sent, self.moving, self.moved = [], set(), [0, 0]

    def emit(self, *events):
        names = {code: key for key, code in zc.KEYS.items()}
        for kind, code, value in events:
            if kind == 2:
                self.moved[code] += value
            else:
                self.sent.append((names[code], bool(value)))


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
        c.update({"y"})
        self.assertEqual(kb.sent, [("k", True), ("k", False), ("d", True)])
        c.update(set())
        self.assertEqual(kb.sent[-1], ("d", False))

    async def test_shared_key_released_by_last_holder(self):
        kb = FakeKeyboard()
        kb.press("L", "y")
        kb.press("R", "y")
        kb.release("L", "y")
        self.assertEqual(kb.sent, [("d", True)])
        kb.release("R", "y")
        self.assertEqual(kb.sent, [("d", True), ("d", False)])

    async def test_pointer_moves_while_held(self):
        kb = FakeKeyboard()
        c = zc.Controller(None, kb, "/dev", zc.V2_LEFT, 0)
        c.update({"right", "up"})
        await asyncio.sleep(0.2)
        c.update({"right"})
        up = kb.moved[1]
        await asyncio.sleep(0.2)
        c.update(set())
        await asyncio.gather(*kb.tasks)
        x, y = kb.moved
        self.assertTrue(60 < x < 400, x)
        self.assertTrue(-200 < y < -20, y)
        self.assertEqual(y, up)
        await asyncio.sleep(0.05)
        self.assertEqual([x, y], kb.moved)
        self.assertEqual(kb.sent, [])

    async def test_a_clicks_and_b_goes_back(self):
        kb = FakeKeyboard()
        c = zc.Controller(None, kb, "/dev", zc.V2_RIGHT, 0)
        c.update({"a"})
        c.update(set())
        c.update({"b"})
        await asyncio.gather(*kb.tasks)
        self.assertEqual(kb.sent, [("click", True), ("click", False), ("esc", True), ("esc", False)])

    async def test_only_right_v2_restarts(self):
        self.assertEqual([zc.Controller(None, None, "", k, 45).idle_restart
                          for k in (zc.V1, zc.V2_RIGHT, zc.V2_LEFT)], [0, 45, 0])


if __name__ == "__main__":
    unittest.main()
