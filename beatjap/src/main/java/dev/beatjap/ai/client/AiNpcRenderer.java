package dev.beatjap.ai.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import dev.beatjap.Beatjap;
import dev.beatjap.ai.AiNpc;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.AABB;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.AddClientReloadListenersEvent;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;

import java.util.List;

@EventBusSubscriber(modid = Beatjap.MOD_ID, value = Dist.CLIENT)
public final class AiNpcRenderer extends EntityRenderer<AiNpc, AiNpcRenderer.State> {
    private final AiNpcMeshes.Role role;

    private AiNpcRenderer(EntityRendererProvider.Context context, AiNpcMeshes.Role role) {
        super(context);
        this.role = role;
        shadowRadius = 0.36F;
    }

    @SubscribeEvent
    public static void registerRenderers(EntityRenderersEvent.RegisterRenderers event) {
        for (var role : AiNpcMeshes.Role.values()) {
            event.registerEntityRenderer(role.entity.get(), context -> new AiNpcRenderer(context, role));
        }
    }

    @SubscribeEvent
    public static void registerReloadListener(AddClientReloadListenersEvent event) {
        event.addListener(Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "ai_meshes"), AiNpcMeshes.INSTANCE);
    }

    static final class State extends EntityRenderState {
        float bodyYaw;
        float headTurn;
        float headPitch;
        float stride;
        boolean animateAccessories;
    }

    @Override
    public State createRenderState() {
        return new State();
    }

    @Override
    protected AABB getBoundingBoxForCulling(AiNpc entity, float partialTick) {
        return super.getBoundingBoxForCulling(entity, partialTick).inflate(0.85, 0.27, 0.85);
    }

    @Override
    public void extractRenderState(AiNpc entity, State state, float partialTick) {
        super.extractRenderState(entity, state, partialTick);
        state.animateAccessories = !entity.isNoAi() && entity.isAlive();
        if (entity.isNoAi()) {
            state.bodyYaw = entity.getYRot(partialTick);
            state.headTurn = 0.0F;
            state.headPitch = 0.0F;
            state.stride = 0.0F;
        } else {
            state.bodyYaw = Mth.rotLerp(partialTick, entity.yBodyRotO, entity.yBodyRot);
            float headYaw = Mth.rotLerp(partialTick, entity.yHeadRotO, entity.yHeadRot);
            state.headTurn = Mth.clamp(Mth.wrapDegrees(headYaw - state.bodyYaw), -27.0F, 27.0F);
            state.headPitch = Mth.clamp(entity.getXRot(partialTick), -13.0F, 13.0F);
            state.stride = Mth.cos(entity.walkAnimation.position(partialTick) * 0.6662F)
                    * entity.walkAnimation.speed(partialTick);
        }
    }

    @Override
    public void submit(State state, PoseStack poseStack, SubmitNodeCollector collector, CameraRenderState camera) {
        if (!state.isInvisible) {
            poseStack.pushPose();
            poseStack.rotateDegrees(Axis.YP, -state.bodyYaw);
            var renderType = RenderTypes.entityCutout(role.texture, false);
            int light = state.lightCoords;
            AiNpcMeshes.INSTANCE.get(role).forEach((part, quads) -> {
                poseStack.pushPose();
                posePart(poseStack, part, state);
                collector.submitCustomGeometry(poseStack, renderType, (pose, buffer) -> draw(quads, pose, buffer, light));
                poseStack.popPose();
            });
            poseStack.popPose();
        }
        super.submit(state, poseStack, collector, camera);
    }

    private void posePart(PoseStack stack, AiNpcMeshes.Part part, State state) {
        switch (part) {
            case HEAD -> {
                float pivot = 23.47F / 16.0F;
                stack.translate(0, pivot, 0);
                stack.rotateDegrees(Axis.YP, -state.headTurn);
                stack.rotateDegrees(Axis.XP, state.headPitch);
                stack.translate(0, -pivot, 0);
            }
            case RIGHT_ARM -> pitch(stack, 22.76F / 16.0F, -state.stride * (role == AiNpcMeshes.Role.CLAUDE ? 3.0F : 8.0F));
            case LEFT_ARM -> pitch(stack, 22.76F / 16.0F, state.stride * 8.0F);
            case RIGHT_LEG -> pitch(stack, 7.82F / 16.0F, state.stride * 22.0F);
            case LEFT_LEG -> pitch(stack, 7.82F / 16.0F, -state.stride * 22.0F);
            case WING_LEFT -> foldWing(stack, state, -1);
            case WING_RIGHT -> foldWing(stack, state, 1);
            case TAIL -> swayTail(stack, state);
            case BODY -> { }
        }
    }

    private static void foldWing(PoseStack stack, State state, int side) {
        if (!state.animateAccessories) {
            return;
        }
        // The model labels wings by X sign. Fold both tips toward negative Z.
        float fold = (1.0F - Mth.cos(state.ageInTicks * 0.115F)) * 3.5F;
        rotateAt(stack, 2.13F * side, 20.62F, -2.84F, fold * side, 0.0F);
    }

    private void swayTail(PoseStack stack, State state) {
        if (!state.animateAccessories) {
            return;
        }
        float phase = state.ageInTicks * 0.1F;
        switch (role) {
            // The whale tail joins at the back edge of the skirt hips.
            case DEEPSEEK -> rotateAt(stack, 0, 14.22F, -2.84F,
                    Mth.sin(phase) * 1.8F, Mth.sin(phase + 0.6F) * 3.2F);
            // The dragon tail hangs from the upper skirt, below the hip rim.
            case CHATGPT -> rotateAt(stack, 0, 14.22F, -2.84F,
                    Mth.sin(phase) * 4.0F, Mth.sin(phase + 0.6F) * 1.8F);
            case CLAUDE -> { }
        }
    }

    private static void rotateAt(PoseStack stack, float x, float y, float z, float yaw, float pitch) {
        // The hinges above are in the same sixteenths of a block as the meshes.
        stack.translate(x / 16.0F, y / 16.0F, z / 16.0F);
        stack.rotateDegrees(Axis.YP, yaw);
        stack.rotateDegrees(Axis.XP, pitch);
        stack.translate(-x / 16.0F, -y / 16.0F, -z / 16.0F);
    }

    private static void pitch(PoseStack stack, float pivot, float angle) {
        stack.translate(0, pivot, 0);
        stack.rotateDegrees(Axis.XP, angle);
        stack.translate(0, -pivot, 0);
    }

    private static void draw(List<AiNpcMeshes.Quad> quads, PoseStack.Pose pose, VertexConsumer buffer, int light) {
        for (var quad : quads) {
            float[] xyz = quad.positions();
            float[] n = quad.normal();
            float[] uv = quad.uv();
            for (int vertex = 0; vertex < 4; vertex++) {
                int p = vertex * 3;
                float u = vertex < 2 ? uv[0] : uv[2];
                float v = vertex == 0 || vertex == 3 ? uv[1] : uv[3];
                buffer.addVertex(pose, xyz[p], xyz[p + 1], xyz[p + 2])
                        .setColor(0xFFFFFFFF).setUv(u, v).setOverlay(OverlayTexture.NO_OVERLAY)
                        .setLight(light).setNormal(pose, n[0], n[1], n[2]);
            }
        }
    }
}
