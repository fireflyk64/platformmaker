"""Headless driver for the Mesen libretro core, via ctypes (for tests).

    from emu import Nes
    n = Nes(open("build/game.nes","rb").read())
    n.frame(p1=A|RIGHT, p2=0)      # advance one frame with pad state
    n.mem[0x86]; n.mem[0x9C9D] = 8 # CPU-bus RAM peek/poke ($0000-$07FF, $6000-$DFFF)
    n.screenshot("x.png")
"""
import ctypes as C, os, sys

CORE = os.environ.get("MESEN_CORE", os.path.expanduser("~/dev/nes-tools/Mesen/Libretro/mesen_libretro.so"))
SYSDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "system")  # holds disksys.rom

# pad bits in SMB / FDS-BIOS order (bit7=A ... bit0=Right)
A, B, SELECT, START, UP, DOWN, LEFT, RIGHT = 0x80, 0x40, 0x20, 0x10, 0x08, 0x04, 0x02, 0x01
# libretro joypad ids -> our bit
_RETRO = {0: B, 2: SELECT, 3: START, 4: UP, 5: DOWN, 6: LEFT, 7: RIGHT, 8: A}

OPTIONS = {
    b"mesen_fdsautoinsertdisk": b"enabled",
    b"mesen_fdsfastforwardload": b"disabled",
    b"mesen_nospritelimit": b"disabled",
    b"mesen_ramstate": b"All 0s (Default)",
    b"mesen_overscan_left": b"None", b"mesen_overscan_right": b"None",
    b"mesen_overscan_up": b"None", b"mesen_overscan_down": b"None",
    b"mesen_ntsc_filter": b"Disabled", b"mesen_palette": b"Default",
    b"mesen_region": b"Auto", b"mesen_overclock": b"None",
    b"mesen_aspect_ratio": b"Auto", b"mesen_screenrotation": b"None",
}


class _Var(C.Structure):
    _fields_ = [("key", C.c_char_p), ("value", C.c_char_p)]


class _GameInfo(C.Structure):
    _fields_ = [("path", C.c_char_p), ("data", C.c_void_p), ("size", C.c_size_t), ("meta", C.c_char_p)]


class _MemDesc(C.Structure):
    _fields_ = [("flags", C.c_uint64), ("ptr", C.c_void_p), ("offset", C.c_size_t), ("start", C.c_size_t),
                ("select", C.c_size_t), ("disconnect", C.c_size_t), ("len", C.c_size_t), ("addrspace", C.c_char_p)]


class _MemMap(C.Structure):
    _fields_ = [("descriptors", C.POINTER(_MemDesc)), ("num", C.c_uint)]


class _Mem:
    def __init__(self):
        self.pages = {}

    def _p(self, a):
        a &= 0xFFFF
        if a < 0x2000:
            a &= 0x7FF
        return self.pages[a >> 8], a & 0xFF

    def __getitem__(self, a):
        if isinstance(a, slice):
            return bytes(self[i] for i in range(a.start, a.stop))
        p, o = self._p(a)
        return p[o]

    def __setitem__(self, a, v):
        if isinstance(v, (bytes, bytearray, list)):
            for i, b in enumerate(v):
                self[a + i] = b
            return
        p, o = self._p(a)
        p[o] = v & 0xFF


class Nes:
    def __init__(self, disk, core=CORE, name="game.nes"):
        """name: the ROM file name the core records (Mesen save states store it and the disk's SHA-1)."""
        self.lib = lib = C.CDLL(core)
        self.audio = None                       # set to a list to collect int16 stereo samples
        self.keep_video = True                  # False: skip copying the frame (faster; no screenshots)
        self.mem = _Mem()
        self.pads = [0, 0]
        self.fb = None
        self.w = self.h = 0
        self.nframe = 0
        self._keep = []
        envt = C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p)
        vidt = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)
        pollt = C.CFUNCTYPE(None)
        statet = C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)
        audt = C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t)
        aud1t = C.CFUNCTYPE(None, C.c_int16, C.c_int16)
        sysdir = C.c_char_p(SYSDIR.encode())

        def env(cmd, data):
            cmd &= 0xFFFF
            if cmd in (9, 31):  # system dir / save dir
                C.cast(data, C.POINTER(C.c_char_p))[0] = sysdir
                return True
            if cmd == 10:  # pixel format
                return True
            if cmd == 15:  # get variable
                v = C.cast(data, C.POINTER(_Var))[0]
                if v.key in OPTIONS:
                    C.cast(data, C.POINTER(_Var))[0].value = OPTIONS[v.key]
                    return True
                return False
            if cmd == 17:  # variable update
                C.cast(data, C.POINTER(C.c_bool))[0] = False
                return True
            if cmd == 36:  # memory maps
                mm = C.cast(data, C.POINTER(_MemMap))[0]
                for i in range(mm.num):
                    d = mm.descriptors[i]
                    self.mem.pages[d.start >> 8] = (C.c_uint8 * 0x100).from_address(d.ptr)
                return True
            return False

        def video(data, w, h, pitch):
            if data and self.keep_video:
                self.w, self.h = w, h
                self.fb = b"".join(C.string_at(data + y * pitch, w * 4) for y in range(h))

        def audio(data, n):
            if self.audio is not None:
                self.audio.append(C.string_at(data, n * 4))
            return n

        def state(port, dev, idx, i):
            if dev == 1 and port < 2:
                return 1 if self.pads[port] & _RETRO.get(i, 0) else 0
            return 0

        cbs = [envt(env), vidt(video), pollt(lambda: None), statet(state), audt(audio), aud1t(lambda l, r: None)]
        self._keep += cbs
        lib.retro_set_environment(cbs[0])
        lib.retro_init()
        lib.retro_set_video_refresh(cbs[1])
        lib.retro_set_input_poll(cbs[2])
        lib.retro_set_input_state(cbs[3])
        lib.retro_set_audio_sample_batch(cbs[4])
        lib.retro_set_audio_sample(cbs[5])
        buf = C.create_string_buffer(bytes(disk), len(disk))
        self._keep.append(buf)
        gi = _GameInfo(name.encode(), C.cast(buf, C.c_void_p), len(disk), None)
        lib.retro_load_game.argtypes = [C.POINTER(_GameInfo)]
        lib.retro_load_game.restype = C.c_bool
        if not lib.retro_load_game(C.byref(gi)):
            raise RuntimeError("retro_load_game failed (is tools/system/disksys.rom present?)")
        lib.retro_serialize_size.restype = C.c_size_t
        lib.retro_serialize.argtypes = [C.c_void_p, C.c_size_t]
        lib.retro_serialize.restype = C.c_bool
        lib.retro_unserialize.argtypes = [C.c_void_p, C.c_size_t]
        lib.retro_unserialize.restype = C.c_bool

    def frame(self, p1=0, p2=0, n=1):
        self.pads = [p1, p2]
        for _ in range(n):
            self.lib.retro_run()
            self.nframe += 1

    def save(self):
        n = self.lib.retro_serialize_size()
        b = C.create_string_buffer(n)
        assert self.lib.retro_serialize(b, n)
        return (b.raw, self.nframe)

    def load(self, st):
        assert self.lib.retro_unserialize(st[0], len(st[0]))
        self.nframe = st[1]

    def image(self, scale=1):
        from PIL import Image
        im = Image.frombuffer("RGBA", (self.w, self.h), self.fb, "raw", "BGRA", 0, 1).convert("RGB")
        return im.resize((self.w * scale, self.h * scale), Image.NEAREST) if scale != 1 else im

    def screenshot(self, path, scale=2):
        self.image(scale).save(path)




def rom(path=None):
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "game.nes")
    return open(path, "rb").read()


def labels(path=None):
    """ld65 -Ln label file -> {name: address}"""
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "game.lbl")
    out = {}
    for line in open(path):
        p = line.split()
        if len(p) == 3:
            out[p[2].lstrip(".")] = int(p[1], 16)
    return out
