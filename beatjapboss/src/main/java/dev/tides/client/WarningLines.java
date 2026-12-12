package dev.tides.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import dev.tides.CombatNet;
import dev.tides.Move;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3f;

/** Ground projections remain readable head-on and at reduced particle settings. */
final class WarningLines {
    private static final int CORAL = 0xFF3B18, VIOLET = 0xDC4DFF, GOLD = 0xFFB71C, PALE = 0xFFF8CA;
    private final PoseStack.Pose pose;
    private final VertexConsumer out;
    private final Vector3f v = new Vector3f();
    private final Vec3 offset;
    private final CombatNet.Warning cue;
    private final float left;

    WarningLines(PoseStack.Pose pose, VertexConsumer out, WhaleRenderer.Frame frame) {
        this.pose = pose;
        this.out = out;
        this.offset = new Vec3(frame.x, frame.y, frame.z);
        this.cue = frame.warning;
        this.left = Math.max(0, cue.hit() - frame.actionTime);
    }

    void draw() {
        var origin = cue.origin().subtract(offset);
        for (int i = 0; i < cue.points().size(); i++) {
            var at = cue.points().get(i).subtract(offset);
            switch (cue.move()) {
                case RAIN, RIFT -> circle(at, cue.move().radius(), true);
                case LUNGE, DIVE -> {
                    boolean dive = cue.move() == Move.DIVE;
                    line(origin, at, dive ? 3.3 : 2.6, false, true);
                    if (dive) circle(at, cue.move().radius(), false);
                }
                case FAN, VOLLEY -> line(origin, at, .28, i > 0, false);
                default -> {}
            }
        }
    }

    private void line(Vec3 origin, Vec3 target, double halfWidth, boolean side, boolean dash) {
        Vec3 ray = target.subtract(origin).horizontal();
        double length = ray.length();
        if (length < .01) return;
        Vec3 axis = ray.scale(1 / length);
        Vec3 perpendicular = new Vec3(axis.z, 0, -axis.x);
        int color = left < 2.5 ? GOLD : side ? VIOLET : CORAL;
        Vec3 start = origin.horizontal().add(0, .072, 0);
        Vec3 end = start.add(axis.scale(length));
        Vec3 width = perpendicular.scale(halfWidth);
        band(start, end, width, color, dash ? .14 : .33);
        for (int sign : new int[]{-1, 1}) {
            Vec3 edge = width.scale(sign).add(0, .014, 0);
            band(start.add(edge), end.add(edge), perpendicular.scale(dash ? .085 : .033), color, .98);
        }
        if (!dash) {
            // A thin suspended ray follows the actual shot. Do not run it through the camera.
            Vec3 tip = origin.lerp(target, .89);
            band(origin, tip, perpendicular.scale(.029), color, .8);
            band(origin, tip, new Vec3(0, .031, 0), color, .8);
        }
        double scale = dash ? .82 : .31;
        for (double d = 1 + (1 - left % 4 / 4) * 2; d < length; d += 2) {
            Vec3 p = start.add(axis.scale(d)).add(0, .024, 0);
            Vec3 back = p.subtract(axis.scale(scale));
            Vec3 wing = perpendicular.scale(scale);
            Vec3 notch = p.subtract(axis.scale(scale * .45));
            quad(p, back.add(wing), notch, back.subtract(wing), PALE, .95);
        }
    }

    private void circle(Vec3 center, double radius, boolean falling) {
        int color = left < 3 ? GOLD : CORAL;
        Vec3 floor = center.add(0, .085, 0);
        double inner = radius * Math.clamp(left / (falling ? 14 : 10), 0, 1);
        Vec3 a = new Vec3(1, 0, 0);
        for (int i = 1; i <= 48; i++) {
            double angle = Math.PI * i / 24;
            Vec3 b = new Vec3(Math.cos(angle), 0, Math.sin(angle));
            Vec3 x = floor.add(a.scale(radius)), y = floor.add(b.scale(radius));
            quad(floor, x, y, floor, color, .19);
            quad(x, y, y.add(0, .135, 0), x.add(0, .135, 0), color, .92);
            quad(x, y, floor.add(b.scale(radius - .14)), floor.add(a.scale(radius - .14)), color, 1);
            if (inner > .09) {
                Vec3 z = floor.add(0, .036, 0);
                quad(z.add(a.scale(inner)), z.add(b.scale(inner)), z.add(b.scale(inner - .08)),
                        z.add(a.scale(inner - .08)), PALE, .9);
            }
            if (i % 6 == 0) {
                Vec3 post = x.add(0, .78, 0);
                band(x, post, new Vec3(a.z, 0, -a.x).scale(.042), PALE, .95);
            }
            a = b;
        }
        if (falling) {
            Vec3 top = floor.add(0, .42 + left * .54, 0);
            for (var width : new Vec3[]{new Vec3(.10, 0, 0), new Vec3(0, 0, .10)}) {
                band(floor, top, width.scale(2.2), color, .31);
                band(floor, top, width.scale(.48), PALE, .85);
            }
        }
    }

    private void band(Vec3 a, Vec3 b, Vec3 width, int color, double opacity) {
        quad(a.subtract(width), a.add(width), b.add(width), b.subtract(width), color, opacity);
    }

    private void quad(Vec3 a, Vec3 b, Vec3 c, Vec3 d, int rgb, double opacity) {
        int argb = ((int)(255 * opacity) << 24) | rgb;
        vertex(a, argb);
        vertex(b, argb);
        vertex(c, argb);
        vertex(d, argb);
    }

    private void vertex(Vec3 p, int argb) {
        pose.pose().transformPosition((float)p.x, (float)p.y, (float)p.z, v);
        out.addVertex(v.x, v.y, v.z, argb, .5F, .5F,
                OverlayTexture.NO_OVERLAY, LightCoordsUtil.FULL_BRIGHT, 0, 1, 0);
    }
}
