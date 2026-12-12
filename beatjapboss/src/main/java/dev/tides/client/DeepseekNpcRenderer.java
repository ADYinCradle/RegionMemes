package dev.tides.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import dev.tides.Tides;
import dev.tides.DeepseekNpc;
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

@EventBusSubscriber(modid = Tides.MOD_ID, value = Dist.CLIENT)
public final class DeepseekNpcRenderer extends EntityRenderer<DeepseekNpc, DeepseekNpcRenderer.State> {
    private static final Identifier TEXTURE = Identifier.fromNamespaceAndPath(Tides.NAMESPACE, "textures/entity/deepseek.png");

    private DeepseekNpcRenderer(EntityRendererProvider.Context context) {
        super(context);
        shadowRadius = 0.36F;
    }

    @SubscribeEvent
    public static void registerRenderers(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(Tides.NPC.get(), DeepseekNpcRenderer::new);
    }

    @SubscribeEvent
    public static void registerReloadListener(AddClientReloadListenersEvent event) {
        event.addListener(Identifier.fromNamespaceAndPath(Tides.MOD_ID, "deepseek_mesh"), DeepseekNpcMesh.INSTANCE);
    }

    static final class State extends EntityRenderState {
        float bodyYaw;
        final DeepseekNpcPose pose = new DeepseekNpcPose();
    }

    @Override
    public State createRenderState() {
        return new State();
    }

    @Override
    protected AABB getBoundingBoxForCulling(DeepseekNpc entity, float partialTick) {
        return super.getBoundingBoxForCulling(entity, partialTick).inflate(0.85, 0.27, 0.85);
    }

    @Override
    public void extractRenderState(DeepseekNpc entity, State state, float partialTick) {
        super.extractRenderState(entity, state, partialTick);
        state.bodyYaw = entity.isNoAi() ? entity.getYRot(partialTick)
                : Mth.rotLerp(partialTick, entity.yBodyRotO, entity.yBodyRot);
        state.pose.prepare(entity, state.bodyYaw, partialTick);
    }

    @Override
    public void submit(State state, PoseStack poseStack, SubmitNodeCollector collector, CameraRenderState camera) {
        if (!state.isInvisible) {
            poseStack.pushPose();
            poseStack.rotateDegrees(Axis.YP, -state.bodyYaw);
            var renderType = RenderTypes.entityCutout(TEXTURE, false);
            int light = state.lightCoords;
            DeepseekNpcMesh.INSTANCE.get().forEach((part, quads) -> {
                poseStack.pushPose();
                state.pose.apply(poseStack, part);
                collector.submitCustomGeometry(poseStack, renderType, (pose, buffer) -> draw(quads, pose, buffer, light));
                poseStack.popPose();
            });
            poseStack.popPose();
        }
        super.submit(state, poseStack, collector, camera);
    }

    private static void draw(List<DeepseekNpcMesh.Quad> quads, PoseStack.Pose pose, VertexConsumer buffer, int light) {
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
