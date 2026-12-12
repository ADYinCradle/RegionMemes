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
        final AiNpcPose pose = new AiNpcPose();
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
        state.bodyYaw = entity.isNoAi() ? entity.getYRot(partialTick)
                : Mth.rotLerp(partialTick, entity.yBodyRotO, entity.yBodyRot);
        state.pose.prepare(role, entity, state.bodyYaw, partialTick);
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
                state.pose.apply(poseStack, part);
                collector.submitCustomGeometry(poseStack, renderType, (pose, buffer) -> draw(quads, pose, buffer, light));
                poseStack.popPose();
            });
            poseStack.popPose();
        }
        super.submit(state, poseStack, collector, camera);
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
