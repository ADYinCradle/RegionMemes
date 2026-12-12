package dev.tides.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.tides.DeepseekNpc;
import dev.tides.client.DeepseekNpcMesh.Part;
import net.minecraft.util.Mth;

/** Per-render-state joint angles. The meshes face +Z, with the right hand at negative X. */
final class DeepseekNpcPose {
    private boolean still;
    private float headYaw, headPitch;
    private float age, breath, gesture, gestureTime;
    private float walk, stride, passing, bounce, air;
    private float shoulderYaw, lean;

    void prepare(DeepseekNpc npc, float bodyYaw, float partialTick) {
        still = npc.isNoAi() || !npc.isAlive();
        if (still) return;

        float look = Mth.rotLerp(partialTick, npc.yHeadRotO, npc.yHeadRot);
        headYaw = Mth.clamp(Mth.wrapDegrees(look - bodyYaw), -40, 40);
        headPitch = Mth.clamp(npc.getXRot(partialTick), -20, 20);

        // Vanilla's smoothed distance clock keeps steps in sync with movement even when FPS varies.
        // Short legs under long skirts need a slightly faster cycle than a full-height humanoid.
        float phase = npc.walkAnimation.position(partialTick) * 0.97F;
        air = npc.onGround() || npc.isPassenger() ? 0 : 1;
        // A normal 0.8-speed stroll measures about 0.27 on the vanilla animation speed scale.
        walk = Math.min(1, npc.walkAnimation.speed(partialTick) / 0.30F) * (1 - air);
        stride = Mth.cos(phase) * walk;
        float swing = Mth.sin(phase);
        passing = swing * walk;
        bounce = swing * passing;

        // Stagger nearby NPCs. Ease both ends of each idle gesture and blend it out while moving.
        int offset = Math.floorMod(npc.getId() * 17, 48);
        age = npc.tickCount + partialTick + offset;
        breath = Mth.sin(age * 0.092F);
        gestureTime = (npc.tickCount + partialTick + 156 - offset) % 156;
        float envelope = Mth.clamp(Math.min(gestureTime / 10, (54 - gestureTime) / 12), 0, 1);
        gesture = envelope * envelope * (3 - 2 * envelope) * (1 - walk) * (1 - walk) * (1 - air);
        shoulderYaw = stride * 5.5F - headYaw * 0.12F;
        lean = -passing * 2.4F + breath * 0.8F;
    }

    void apply(PoseStack stack, Part part) {
        if (still) return;
        switch (part) {
            case RIGHT_LEG, LEFT_LEG -> leg(stack, part == Part.RIGHT_LEG ? -1 : 1);
            case SKIRT, TAIL, TAIL_TIP -> {
                // The hips turn opposite the shoulders. Both tail sections inherit that turn.
                stack.translate(passing * 0.4F / 16, bounce * 0.32F / 16, 0);
                joint(stack, 0, 15.8F, 0, -1.5F * walk + air * 3, -stride * 5, -passing * 2.3F);
                if (part == Part.TAIL || part == Part.TAIL_TIP) {
                    tail(stack, part == Part.TAIL_TIP);
                }
            }
            default -> {
                stack.translate(passing * 0.4F / 16, (bounce * 0.48F + breath * 0.11F) / 16, 0);
                joint(stack, 0, 16, 0, 3 * walk + air * 6, shoulderYaw, lean);
                switch (part) {
                    case HEAD -> head(stack);
                    case HAIR -> joint(stack, 0, 23.7F, -2.8F,
                            6 * walk + breath * 2 + air * 12, -shoulderYaw * 0.6F, -lean * 1.6F);
                    case RIGHT_ARM, RIGHT_FOREARM -> arm(stack, -1, part == Part.RIGHT_FOREARM);
                    case LEFT_ARM, LEFT_FOREARM -> arm(stack, 1, part == Part.LEFT_FOREARM);
                    default -> { } // The bodice already has the shoulder transform.
                }
            }
        }
    }

    private void head(PoseStack stack) {
        float pitch = headPitch - 2 * walk + 1.7F * breath;
        float roll = -lean * 0.65F;
        float yaw = -headYaw - shoulderYaw;
        roll += gesture * 8;
        pitch += gesture * 4;
        joint(stack, 0, 23.47F, 0, pitch, yaw, roll);
    }

    private void leg(PoseStack stack, int side) {
        float pivot = 6;
        float angle = -side * (stride * 38 + air * 21);
        // Keep a heel or toe planted during the supporting half-cycle. Lift only the passing foot.
        float radians = angle * Mth.DEG_TO_RAD;
        float sole = angle > 0 ? 1.6F : 2.5F;
        float contact = pivot * (Mth.cos(radians) - 1) + sole * Math.abs(Mth.sin(radians));
        float lift = Math.max(0, -side * passing) * 1.6F;
        stack.translate(0, (contact + lift) / 16, 0);
        joint(stack, side * 1.46F, pivot, 0, angle, 0, 0);
    }

    private void arm(PoseStack stack, int side, boolean forearm) {
        float pitch = side * (stride * 31 + 3 * breath) - 3;
        float spread = 5 + 2.5F * breath + 5 * walk + 22 * air;
        float bend = -5 - 13 * Math.max(0, -side * stride);
        float wave = 0;
        float elbow = 17.6F;
        if (side < 0) {
            spread += gesture * 39;
            pitch -= gesture * 17;
            wave = gesture * (105 + 22 * Mth.sin(gestureTime * 0.37F));
        }
        joint(stack, side * 4.34F, 21.95F, 0, pitch, 0, side * spread);
        if (forearm) joint(stack, side * 4.34F, elbow, 0, bend, 0, side * wave);
    }

    private void tail(PoseStack stack, boolean tip) {
        float phase = age * 0.125F;
        float swing = Mth.sin(phase);
        float follow = Mth.sin(phase - 0.9F);
        joint(stack, 0, 14.22F, -3.65F, 5 + breath * 4, 7 + swing * 8,
                10 * swing + 7 * passing + 10 * gesture);
        if (tip) joint(stack, 5.8F, 9.6F, -5, 0, 6 * follow, 18 * follow);
    }

    private static void joint(PoseStack stack, float x, float y, float z, float pitch, float yaw, float roll) {
        stack.translate(x / 16, y / 16, z / 16);
        if (yaw != 0) stack.rotateDegrees(Axis.YP, yaw);
        if (roll != 0) stack.rotateDegrees(Axis.ZP, roll);
        if (pitch != 0) stack.rotateDegrees(Axis.XP, pitch);
        stack.translate(-x / 16, -y / 16, -z / 16);
    }
}
