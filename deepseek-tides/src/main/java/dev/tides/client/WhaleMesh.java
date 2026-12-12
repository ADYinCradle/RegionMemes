package dev.tides.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.util.Mth;
import org.joml.Vector3f;

/** Small rigging toolbox for bent fins, overlapping plate armour and cut gems.
 * Positive colours take the body's light. The sign bit marks self-lit inlays. */
abstract class WhaleMesh {
    static final int VOID = 0x080E20, INK = 0x101D42, DEEP = 0x172D69, BLUE = 0x254CAC,
            AZURE = 0x416AE2, LAPIS = 0x243D91, EDGE = 0x779DFF, MIST = 0xA4C4EC,
            SILK = 0xD4E5FB, PEARL = 0xFFFCEA, GOLD = 0xF6B552, RIM = 0xFFDE94, BRASS = 0x996241,
            LIGHT = 0xFFE4FFFF, AQUA = 0xFF52F5FF, SURF = 0xFF159CEF, AURA = 0xFF2970DE;
    final PoseStack bones = new PoseStack();
    final WhaleMotion m;
    private final VertexConsumer out;
    private final int baseLight, overlay;
    private final Vector3f pos = new Vector3f(), normal = new Vector3f(), edge = new Vector3f();

    WhaleMesh(WhaleRenderer.Frame frame, PoseStack.Pose base, VertexConsumer out) {
        m = new WhaleMotion(frame);
        this.out = out;
        bones.last().set(base);
        baseLight = frame.ambient;
        overlay = frame.overlay;
    }

    void at(float x, float y, float z) { bones.pushPose(); bones.translate(x, y, z); }
    void end() { bones.popPose(); }
    void pitch(float a) { bones.rotateDegrees(Axis.XP, a); }
    void yaw(float a) { bones.rotateDegrees(Axis.YP, a); }
    void roll(float a) { bones.rotateDegrees(Axis.ZP, a); }
    void scale(float x, float y, float z) { bones.scale(x, y, z); }

    static Vector3f p(float x, float y, float z) { return new Vector3f(x, y, z); }
    static float sin(float degrees) { return Mth.sin(degrees * Mth.DEG_TO_RAD); }
    static float cos(float degrees) { return Mth.cos(degrees * Mth.DEG_TO_RAD); }

    private void vertex(Vector3f point, int color, float u, float v) {
        bones.last().pose().transformPosition(point, pos);
        out.addVertex(pos.x, pos.y, pos.z, color | 0xFF000000, u, v,
                color < 0 ? OverlayTexture.NO_OVERLAY : overlay, color < 0 ? LightCoordsUtil.FULL_BRIGHT : baseLight,
                normal.x, normal.y, normal.z);
    }

    void face(int color, Vector3f a, Vector3f b, Vector3f c, Vector3f d) {
        b.sub(a, normal).cross(c.sub(a, edge));
        if (normal.lengthSquared() < .0000000001F) return;
        normal.normalize();
        bones.last().transformNormal(normal, normal);
        vertex(a, color, 0, 0);
        vertex(b, color, 1, 0);
        vertex(c, color, 1, 1);
        vertex(d, color, 0, 1);
    }

    // Tapered rectangular segment, local X is the long axis. The first end is at the joint.
    void spar(int color, float length, float h, float d, float h2, float d2) {
        Vector3f a = p(0, -h, d), b = p(0, h, d), c = p(0, h, -d), e = p(0, -h, -d);
        Vector3f f = p(length, -h2, d2), g = p(length, h2, d2), k = p(length, h2, -d2), l = p(length, -h2, -d2);
        face(color, a, f, g, b);
        face(color, b, g, k, c);
        face(color, c, k, l, e);
        face(color, e, l, f, a);
        face(color, a, b, c, e);
        face(color, f, l, k, g);
    }

    void stroke(int color, float x, float y, float z, float dx, float dy, float r, float tip) {
        at(x, y, z);
        roll((float)Math.toDegrees(Math.atan2(dy, dx)));
        spar(color, (float)Math.hypot(dx, dy), r, r, tip, tip);
        end();
    }

    void gem(int left, int right, float w, float h, float d) {
        Vector3f a = p(0, h, 0), b = p(-w, 0, 0), c = p(0, -h, 0), e = p(w, 0, 0);
        Vector3f f = p(0, 0, d), g = p(0, 0, -d);
        face(left, a, b, f, f);
        face(right, b, c, f, f);
        face(right, c, e, f, f);
        face(left, e, a, f, f);
        face(right, b, a, g, g);
        face(left, c, b, g, g);
        face(left, e, c, g, g);
        face(right, a, e, g, g);
    }

    /** Two elliptical cross sections from aft to front, with lighter ventral pleats. */
    void shell(int top, int belly, float back, float r, float h, float front, float r2, float h2) {
        Vector3f a = p(r, 0, back), b = p(r2, 0, front);
        for (int i = 1; i <= 16; i++) {
            float u = cos(i * 22.5F), v = sin(i * 22.5F);
            Vector3f c = p(r * u, h * v, back), d = p(r2 * u, h2 * v, front);
            int color = i >= 10 && i <= 15 ? belly : top;
            face(color, a, c, d, b);
            a = c;
            b = d;
        }
    }

    void iris(int color, float inner, float outer, float z, float arc, float span, int segments) {
        float step = span / segments;
        for (int i = 0; i < segments; i++) {
            float a = arc + i * step, b = a + step;
            face(color, p(cos(a) * inner, sin(a) * inner, z), p(cos(a) * outer, sin(a) * outer, z),
                    p(cos(b) * outer, sin(b) * outer, z), p(cos(b) * inner, sin(b) * inner, z));
        }
    }
}
