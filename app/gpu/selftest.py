"""Verify a real OpenGL core shader, VAO and pixel readback on the private Xvfb."""
import ctypes as C
import os

P, I, U, L, B = C.c_void_p, C.c_int, C.c_uint, C.c_ulong, C.c_char_p
ref = C.byref

def function(lib, name, result, *args):
    f = getattr(lib, name)
    f.restype, f.argtypes = result, args
    return f

def attributes(*entries):
    return (I * (len(entries) + 1))(*entries, 0)

def verify():
    if os.environ.get("GALLIUM_DRIVER") != "virpipe" or not os.environ.get("VTEST_SOCKET_NAME"):
        raise RuntimeError("The GPU self-test requires its private virpipe socket")
    x = C.CDLL("libX11.so.6")
    gl = C.CDLL("libGL.so.1")
    display = function(x, "XOpenDisplay", P, B)(None)
    if not display:
        raise RuntimeError("Private X display is unavailable")
    n = I()
    configs = function(gl, "glXChooseFBConfig", C.POINTER(P), P, I, C.POINTER(I), C.POINTER(I))(
        display, 0, attributes(0x8010, 4, 0x8011, 1, 8, 8, 9, 8, 10, 8), ref(n))
    if not n.value:
        raise RuntimeError("No OpenGL pbuffer configuration")
    pbuffer = function(gl, "glXCreatePbuffer", L, P, P, C.POINTER(I))(
        display, configs[0], attributes(0x8041, 16, 0x8040, 16))
    address = function(gl, "glXGetProcAddressARB", P, B)(b"glXCreateContextAttribsARB")
    if not address:
        raise RuntimeError("GLX_ARB_create_context unavailable")
    create_context = C.CFUNCTYPE(P, P, P, P, I, C.POINTER(I))(address)
    context = create_context(display, configs[0], None, 1, attributes(0x2091, 3, 0x2092, 2, 0x9126, 1))
    make_current = function(gl, "glXMakeContextCurrent", I, P, L, L, P)
    if not context or not pbuffer or not make_current(display, pbuffer, pbuffer, context):
        raise RuntimeError("Cannot create the OpenGL 3.2 core context")
    string = function(gl, "glGetString", B, U)
    renderer = (string(0x1f01) or b"").decode(errors="replace")
    if "virgl" not in renderer.lower() or any(name in renderer.lower() for name in ("llvmpipe", "softpipe", "swrast")):
        raise RuntimeError("A hardware virgl renderer is unavailable")
    try:
        verify_drawing(gl)
        print(renderer)
    finally:
        make_current(display, 0, 0, None)
        function(gl, "glXDestroyContext", None, P, P)(display, context)
        function(gl, "glXDestroyPbuffer", None, P, L)(display, pbuffer)
        function(x, "XFree", I, P)(configs)
        function(x, "XCloseDisplay", I, P)(display)

def verify_drawing(gl):
    vertex = b"#version 150\nvoid main(){gl_Position=vec4(0,0,0,1);}"
    geometry = b"""#version 400 core
layout(points) in;
layout(triangle_strip, max_vertices=3) out;
void main() {
    vec2 p[3] = vec2[](vec2(-1,-1), vec2(3,-1), vec2(-1,3));
    for (int i=0; i<3; i++) {
        gl_Position = vec4(p[i], 0, 1);
        EmitVertex();
    }
    EndPrimitive();
}
"""
    fragment = b"""#version 150
layout(std140) uniform Sample { vec4 rgba; };
out vec4 color;
void main(){color=rgba;}
"""
    program = function(gl, "glCreateProgram", U)()
    status = I()
    for kind, source in ((0x8b31, vertex), (0x8dd9, geometry), (0x8b30, fragment)):
        shader = function(gl, "glCreateShader", U, U)(kind)
        source_ptr = B(source)
        function(gl, "glShaderSource", None, U, I, C.POINTER(B), C.POINTER(I))(shader, 1, ref(source_ptr), None)
        function(gl, "glCompileShader", None, U)(shader)
        function(gl, "glGetShaderiv", None, U, U, C.POINTER(I))(shader, 0x8b81, ref(status))
        if not status.value:
            raise RuntimeError("GPU shader compilation failed")
        function(gl, "glAttachShader", None, U, U)(program, shader)
    function(gl, "glLinkProgram", None, U)(program)
    function(gl, "glGetProgramiv", None, U, U, C.POINTER(I))(program, 0x8b82, ref(status))
    if not status.value:
        raise RuntimeError("Shader linking failed")
    function(gl, "glUseProgram", None, U)(program)
    # Angelica streams uniforms through mapBufferRange in the 1.7.10 client.
    # Make the pixel verification below depend on a value written this way.
    block = function(gl, "glGetUniformBlockIndex", U, U, B)(program, b"Sample")
    if block == 0xffffffff:
        raise RuntimeError("The shader does not expose a uniform block")
    function(gl, "glUniformBlockBinding", None, U, U, U)(program, block, 0)
    buffer = U()
    target = 0x8a11  # GL_UNIFORM_BUFFER
    function(gl, "glGenBuffers", None, I, C.POINTER(U))(1, ref(buffer))
    function(gl, "glBindBuffer", None, U, U)(target, buffer)
    function(gl, "glBufferData", None, U, C.c_ssize_t, P, U)(target, 256, None, 0x88e0)
    flags = 0x02 | 0x04 | 0x20  # WRITE, INVALIDATE_RANGE, UNSYNCHRONIZED
    ptr = function(gl, "glMapBufferRange", P, U, C.c_ssize_t, C.c_ssize_t, U)(target, 0, 16, flags)
    if not ptr:
        raise RuntimeError("Cannot map the uniform buffer")
    rgba = (C.c_float * 4)(0, 1, 1, 1)
    C.memmove(ptr, rgba, C.sizeof(rgba))
    if not function(gl, "glUnmapBuffer", C.c_ubyte, U)(target):
        raise RuntimeError("Uniform buffer write failed")
    function(gl, "glBindBufferRange", None, U, U, U, C.c_ssize_t, C.c_ssize_t)(target, 0, buffer, 0, 16)
    vao = U()
    function(gl, "glGenVertexArrays", None, I, C.POINTER(U))(1, ref(vao))
    function(gl, "glBindVertexArray", None, U)(vao)
    function(gl, "glViewport", None, I, I, I, I)(0, 0, 16, 16)
    function(gl, "glDrawArrays", None, U, I, I)(0, 0, 1)
    pixel = (C.c_ubyte * 4)()
    function(gl, "glReadPixels", None, I, I, I, I, U, U, P)(8, 8, 1, 1, 0x1908, 0x1401, pixel)
    if list(pixel) != [0, 255, 255, 255] or function(gl, "glGetError", U)():
        raise RuntimeError("GPU shader readback failed")

if __name__ == "__main__":
    verify()
