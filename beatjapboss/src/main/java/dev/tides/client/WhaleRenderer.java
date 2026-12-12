package dev.tides.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.tides.CombatNet;
import dev.tides.Move;
import dev.tides.Tides;
import dev.tides.WhaleEmpress;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.Identifier;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.world.phys.AABB;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;

@EventBusSubscriber(modid = Tides.MOD_ID, value = Dist.CLIENT)
public final class WhaleRenderer extends EntityRenderer<WhaleEmpress, WhaleRenderer.Frame> {
    // The vertex colours carry the material palette. Snow adds a fine, neutral pixel grain.
    private static final Identifier SURFACE = Identifier.withDefaultNamespace("textures/block/snow.png");

    @SubscribeEvent
    public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(Tides.BOSS.get(), WhaleRenderer::new);
    }

    private WhaleRenderer(EntityRendererProvider.Context context) {
        super(context);
        shadowRadius = 2.2F;
    }

    static final class Frame extends EntityRenderState {
        int phase, overlay, ambient;
        float yaw, actionTime, gait, speed, death;
        Move action;
        CombatNet.Warning warning;
    }

    @Override public Frame createRenderState() { return new Frame(); }

    @Override
    protected AABB getBoundingBoxForCulling(WhaleEmpress boss, float partialTick) {
        // Eclipse and flukes extend well beyond the body hitbox.
        double reach = boss.warning() == null ? 9 : 68;
        return boss.getBoundingBox().inflate(reach, 10, reach);
    }

    @Override
    public void extractRenderState(WhaleEmpress boss, Frame frame, float delta) {
        super.extractRenderState(boss, frame, delta);
        frame.action = boss.move();
        frame.phase = boss.phase();
        frame.actionTime = boss.moveAge() + delta;
        frame.warning = boss.warning();
        frame.yaw = frame.action == Move.IDLE ? boss.getYRot(delta) : boss.facingYaw();
        frame.gait = boss.walkAnimation.position(delta) * .65F;
        frame.speed = Math.min(1, boss.walkAnimation.speed(delta) * 1.7F);
        frame.overlay = OverlayTexture.pack(0F, boss.hurtTime > 6);
        frame.ambient = LightCoordsUtil.lightCoordsWithEmission(frame.lightCoords, 10);
        frame.death = boss.deathTime == 0 ? 0 : WhaleMotion.ease(boss.deathTime + delta, 0, 20);
    }

    @Override
    public void submit(Frame frame, PoseStack stack, SubmitNodeCollector nodes, CameraRenderState camera) {
        if (!frame.isInvisible) {
            if (frame.death == 0 && frame.warning != null) {
                nodes.submitCustomGeometry(stack, RenderTypes.entityTranslucent(SURFACE, false),
                        (base, out) -> new WarningLines(base, out, frame).draw());
            }
            stack.pushPose();
            stack.rotateDegrees(Axis.YP, -frame.yaw);
            if (frame.death > 0) {
                stack.translate(0, -1.5F * frame.death, 0);
                stack.rotateDegrees(Axis.ZP, frame.death * -17);
                float scale = 1 - .98F * frame.death * frame.death;
                stack.scale(scale, scale, scale);
            }
            nodes.submitCustomGeometry(stack, RenderTypes.entityCutout(SURFACE, false),
                    (base, out) -> new WhaleModel(frame, base, out).draw());
            if (WhaleWake.visible(frame)) {
                nodes.submitCustomGeometry(stack, RenderTypes.entityTranslucent(SURFACE, false),
                        (base, out) -> new WhaleWake(base, out).draw(frame));
            }
            stack.popPose();
        }
        super.submit(frame, stack, nodes, camera);
    }
}
