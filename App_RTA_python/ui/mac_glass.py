import ctypes
import ctypes.util
import sys


def enable_macos_liquid_glass(window, corner_radius: float = 0.0) -> bool:
    """Kích hoạt nền Liquid Glass thật của macOS 27 mà giữ nguyên hit-test thanh tiêu đề (double-click zoom)."""
    if sys.platform != "darwin":
        return False

    try:
        from PyQt6.QtGui import QGuiApplication
        if QGuiApplication.platformName() != "cocoa":
            return False

        objc_path = ctypes.util.find_library("objc")
        if not objc_path:
            return False
        objc = ctypes.cdll.LoadLibrary(objc_path)
        ctypes.cdll.LoadLibrary("/System/Library/Frameworks/AppKit.framework/AppKit")
    except Exception:
        return False

    class NSPoint(ctypes.Structure):
        _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]

    class NSSize(ctypes.Structure):
        _fields_ = [("width", ctypes.c_double), ("height", ctypes.c_double)]

    class NSRect(ctypes.Structure):
        _fields_ = [("origin", NSPoint), ("size", NSSize)]

    objc.objc_getClass.restype = ctypes.c_void_p
    objc.objc_getClass.argtypes = [ctypes.c_char_p]
    objc.sel_registerName.restype = ctypes.c_void_p
    objc.sel_registerName.argtypes = [ctypes.c_char_p]
    objc.object_getClassName.restype = ctypes.c_char_p
    objc.object_getClassName.argtypes = [ctypes.c_void_p]

    def sel(name: bytes) -> int:
        return objc.sel_registerName(name)

    msg_ptr = ctypes.cast(objc.objc_msgSend, ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p))
    msg_ptr_arg = ctypes.cast(objc.objc_msgSend, ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p))
    msg_ptr_idx = ctypes.cast(objc.objc_msgSend, ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong))
    msg_ulong = ctypes.cast(objc.objc_msgSend, ctypes.CFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p, ctypes.c_void_p))
    msg_void_bool = ctypes.cast(objc.objc_msgSend, ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_bool))
    msg_void_int = ctypes.cast(objc.objc_msgSend, ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_long))
    msg_void_ulong = ctypes.cast(objc.objc_msgSend, ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong))
    msg_void_double = ctypes.cast(objc.objc_msgSend, ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_double))
    msg_init_rect = ctypes.cast(objc.objc_msgSend, ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, NSRect))
    msg_frame = ctypes.cast(objc.objc_msgSend, ctypes.CFUNCTYPE(NSRect, ctypes.c_void_p, ctypes.c_void_p))
    msg_add_sub = ctypes.cast(
        objc.objc_msgSend,
        ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_long, ctypes.c_void_p),
    )
    msg_color = ctypes.cast(
        objc.objc_msgSend,
        ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double),
    )

    try:
        qnsview = int(window.winId())
        if not qnsview:
            return False

        nswin = msg_ptr(qnsview, sel(b"window"))
        superview = msg_ptr(qnsview, sel(b"superview"))
        if not nswin or not superview:
            return False

        nscolor_cls = objc.objc_getClass(b"NSColor")
        clear_color = msg_ptr(nscolor_cls, sel(b"clearColor"))
        msg_void_bool(nswin, sel(b"setOpaque:"), False)
        msg_ptr_arg(nswin, sel(b"setBackgroundColor:"), clear_color)

        # Giữ thanh tiêu đề chuẩn macOS (không bật titlebarAppearsTransparent)
        # để double-click thanh tiêu đề luôn phóng đầy màn hình bình thường
        nsapp_cls = objc.objc_getClass(b"NSAppearance")
        nsstr_cls = objc.objc_getClass(b"NSString")
        msg_str = ctypes.cast(objc.objc_msgSend, ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p))
        aqua_str = msg_str(nsstr_cls, sel(b"stringWithUTF8String:"), b"NSAppearanceNameAqua")
        aqua_app = msg_ptr_arg(nsapp_cls, sel(b"appearanceNamed:"), aqua_str)
        if aqua_app:
            msg_ptr_arg(nswin, sel(b"setAppearance:"), aqua_app)

        # Tái sử dụng NSVisualEffectView có sẵn của NSThemeFrame (không tạo trùng lớp & không cản titlebar)
        qframe = msg_frame(qnsview, sel(b"frame"))
        existing_vev = None
        subs = msg_ptr(superview, sel(b"subviews"))
        if subs:
            cnt = msg_ulong(subs, sel(b"count"))
            for i in range(cnt):
                v = msg_ptr_idx(subs, sel(b"objectAtIndex:"), i)
                if v and objc.object_getClassName(v) == b"NSVisualEffectView":
                    existing_vev = v
                    break

        if existing_vev:
            msg_void_int(existing_vev, sel(b"setMaterial:"), 21)     # UnderWindowBackground
            msg_void_int(existing_vev, sel(b"setBlendingMode:"), 0)  # BehindWindow
            msg_void_int(existing_vev, sel(b"setState:"), 1)         # Active
        else:
            vev_cls = objc.objc_getClass(b"NSVisualEffectView")
            if vev_cls:
                vev = msg_init_rect(msg_ptr(vev_cls, sel(b"alloc")), sel(b"initWithFrame:"), qframe)
                msg_void_int(vev, sel(b"setMaterial:"), 21)
                msg_void_int(vev, sel(b"setBlendingMode:"), 0)
                msg_void_int(vev, sel(b"setState:"), 1)
                msg_void_ulong(vev, sel(b"setAutoresizingMask:"), 18)
                msg_add_sub(superview, sel(b"addSubview:positioned:relativeTo:"), vev, -1, qnsview)

        # NSGlassEffectView (Liquid Glass macOS 27) CHỈ phủ đúng khung qnsview phía dưới titlebar
        # để không chặn sự kiện double-click zoom trên NSTitlebarView
        glass_cls = objc.objc_getClass(b"NSGlassEffectView")
        if glass_cls:
            glass = msg_init_rect(msg_ptr(glass_cls, sel(b"alloc")), sel(b"initWithFrame:"), qframe)
            msg_void_int(glass, sel(b"setStyle:"), 0)  # Regular
            msg_void_double(glass, sel(b"setCornerRadius:"), float(corner_radius))
            tint = msg_color(nscolor_cls, sel(b"colorWithSRGBRed:green:blue:alpha:"), 0.86, 0.90, 0.94, 0.22)
            if tint:
                msg_ptr_arg(glass, sel(b"setTintColor:"), tint)
            msg_void_ulong(glass, sel(b"setAutoresizingMask:"), 18)  # Width | Height sizable
            msg_add_sub(superview, sel(b"addSubview:positioned:relativeTo:"), glass, -1, qnsview)

        return True
    except Exception:
        return False
