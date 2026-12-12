package dev.tides.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import dev.tides.Move;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.util.Mth;
import org.joml.Vector3f;

/** Continuous contact cues for the short intervals between the server's particle
 * bursts. They stay readable even if the player's camera is right under a wing. */
final class WhaleWake {
    private final Vector3f point = new Vector3f();
    private final PoseStack.Pose pose;
    private final VertexConsumer out;

    WhaleWake(PoseStack.Pose pose, VertexConsumer out) {
        this.pose = pose;
        this.out = out;
    }

    static boolean visible(WhaleRenderer.Frame frame) {
        return frame.death == 0 && frame.action.radius() > 0 && frame.action != Move.DIVE && frame.action != Move.RIFT &&
                frame.actionTime < Math.max(frame.action.hit, frame.action.second) + 5;
    }

    void draw(WhaleRenderer.Frame frame) {
        Move move = frame.action;
        float time = frame.actionTime;
        boolean second = move.second > 0 && time > move.hit + 4;
        float dt = time - (second ? move.second : move.hit);
        boolean echo = second && (move == Move.ECHO || move == Move.GRAVITY);
        boolean sweep = move.halfAngle() < 180;
        float radius = second && move == Move.GRAVITY ? 13 : move.radius();
        float span = move.halfAngle();
        float mid = move.wingOffset(second);
        int color = echo ? 0xC28AFF : 0x53E5FF;
        if (dt < -7 || dt > 4) return;
        float lead = WhaleMotion.ease(dt, -7, -1);
        float fade = 1 - WhaleMotion.ease(dt, .2F, 4);
        float start = mid - span;
        float end = mid + span;
        ring(start, end, radius - .11F, radius, .083F, .105F, color, .66F * lead * fade);
        if (echo && !sweep) ring(start, end, 6, 6.12F, .085F, .11F, color, .74F * lead * fade);
        if (dt < -3.5F) return;
        if (sweep) {
            float advance = WhaleMotion.ease(dt, -3.5F, .12F);
            if (second && !echo) start += (1 - advance) * span * 2;
            else end -= (1 - advance) * span * 2;
            float height = .97F + .13F * dt;
            ring(start, end, radius - 2.6F, radius - .11F, height - .35F, height, color, .38F * fade);
            ring(start, end, radius - .11F, radius, height, height + .06F, 0xEFFFFF, .94F * fade);
        } else if (dt >= 0) {
            float edge = radius - 1.2F * fade;
            ring(start, end, edge, radius, .07F, .65F * fade, color, .5F * fade);
            ring(start, end, radius - .09F, radius, .59F * fade, .7F * fade, 0xFFFFD3, .86F * fade);
        }
    }

    private void ring(float start, float end, float inner, float outer, float h1, float h2, int color, float alpha) {
        if (alpha < .10F) return;
        int count = Mth.ceil((end - start) / 5);
        int argb = ((int)(alpha * 255) << 24) | color;
        for (int i = 0; i < count; i++) {
            float a = start + i * (end - start) / count, b = start + (i + 1) * (end - start) / count;
            vertex(inner, h1, a, argb);
            vertex(outer, h2, a, argb);
            vertex(outer, h2, b, argb);
            vertex(inner, h1, b, argb);
        }
    }

    private void vertex(float r, float y, float angle, int argb) {
        pose.pose().transformPosition(WhaleMesh.sin(angle) * r, y, WhaleMesh.cos(angle) * r, point);
        out.addVertex(point.x, point.y, point.z, argb, .5F, .5F,
                OverlayTexture.NO_OVERLAY, LightCoordsUtil.FULL_BRIGHT, 0, 1, 0);
    }
}
