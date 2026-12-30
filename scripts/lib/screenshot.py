"""Write the X root window as a PNG on stdout, and its number of colours on stderr."""
import ctypes
import sys

gdk, pixbuf, glib = (ctypes.CDLL(name) for name in ('libgdk-3.so.0', 'libgdk_pixbuf-2.0.so.0', 'libglib-2.0.so.0'))
for function in (gdk.gdk_get_default_root_window, gdk.gdk_pixbuf_get_from_window, pixbuf.gdk_pixbuf_get_pixels):
    function.restype = ctypes.c_void_p
if not gdk.gdk_init_check(None, None):
    sys.exit('no X display yet')
root = ctypes.c_void_p(gdk.gdk_get_default_root_window())
width, height = gdk.gdk_window_get_width(root), gdk.gdk_window_get_height(root)
shot = ctypes.c_void_p(gdk.gdk_pixbuf_get_from_window(root, 0, 0, width, height))
stride = pixbuf.gdk_pixbuf_get_rowstride(shot)
pixels = ctypes.string_at(pixbuf.gdk_pixbuf_get_pixels(shot), stride * height)
if not pixbuf.gdk_pixbuf_save(shot, b'/dev/stdout', b'png', None, None):
    sys.exit('no PNG')
print(len({pixels[i:i + 3] for y in range(height) for i in range(y * stride, y * stride + width * 3, 3)}), file=sys.stderr)
