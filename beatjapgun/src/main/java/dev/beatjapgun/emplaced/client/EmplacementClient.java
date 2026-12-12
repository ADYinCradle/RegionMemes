package dev.beatjapgun.emplaced.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.QuadInstance;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import dev.beatjapgun.emplaced.EmplacementItem;
import dev.beatjapgun.emplaced.EmplacementSeat;
import dev.beatjapgun.emplaced.Emplacements;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.block.dispatch.BlockStateModelPart;
import net.minecraft.client.renderer.entity.NoopRenderer;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.util.RandomSource;
import net.minecraft.util.context.ContextKey;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.neoforged.neoforge.client.event.ExtractLevelRenderStateEvent;
import net.neoforged.neoforge.client.event.RenderGuiLayerEvent;
import net.neoforged.neoforge.client.event.SubmitCustomGeometryEvent;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class EmplacementClient {
    private static final ContextKey<Preview> PREVIEW = new ContextKey<>(Armory.id("emplacement_preview"));
    private static @Nullable Preview preview;
    private static @Nullable Component hint;

    @SubscribeEvent public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(Emplacements.SEAT.get(), NoopRenderer::new);
    }

    public record Preview(BlockPos pos, boolean allowed, List<BlockStateModelPart> parts) {
        public void submit(PoseStack poses, SubmitNodeCollector submits, Vec3 camera) {
            poses.pushPose();
            poses.translate(pos.getX() - camera.x, pos.getY() - camera.y, pos.getZ() - camera.z);
            submits.submitCustomGeometry(poses, RenderTypes.entityTranslucent(TextureAtlas.LOCATION_BLOCKS), (pose, vertices) -> {
                var tint = new QuadInstance();
                tint.setColor(allowed ? 0xAA54FF85 : 0xAAFF4940);
                tint.setLightCoords(LightCoordsUtil.FULL_BRIGHT);
                tint.setOverlayCoords(OverlayTexture.NO_OVERLAY);
                for (var part : parts) {
                    for (var quad : part.getQuads(null)) vertices.putBakedQuad(pose, quad, tint);
                    for (var face : Direction.values())
                        for (var quad : part.getQuads(face)) vertices.putBakedQuad(pose, quad, tint);
                }
            });
            poses.popPose();
        }
    }

    public static Preview preview(Minecraft client, EmplacementItem item, BlockPlaceContext context) {
        var state = item.getBlock().getStateForPlacement(context);
        var parts = new ArrayList<BlockStateModelPart>();
        client.getModelManager().getBlockStateModelSet().get(state).collectParts(RandomSource.create(0), parts);
        return new Preview(context.getClickedPos(), item.canDeploy(context, state), parts);
    }

    public static Component prompt(Minecraft client, EmplacementBlockEntity emplacement) {
        if (!emplacement.ready()) return Component.translatable("emplaced.beatjapgun.deploying");
        if (emplacement.occupied()) return Component.translatable("emplaced.beatjapgun.occupied");
        return Component.translatable("emplaced.beatjapgun.enter", client.options.keyUse.getTranslatedKeyMessage(),
                client.options.keyShift.getTranslatedKeyMessage());
    }

    @SubscribeEvent public static void tick(ClientTickEvent.Post event) {
        preview = null;
        hint = null;
        var client = Minecraft.getInstance();
        var player = client.player;
        if (player == null || !player.isAlive() || player.isSpectator() || client.gui.screen() != null) return;
        if (player.getVehicle() instanceof EmplacementSeat) {
            hint = Component.translatable("emplaced.beatjapgun.leave", client.options.keyShift.getTranslatedKeyMessage());
            return;
        }
        if (!(client.hitResult instanceof BlockHitResult hit) || hit.getType() != HitResult.Type.BLOCK) return;
        for (var hand : InteractionHand.values()) {
            var stack = player.getItemInHand(hand);
            if (stack.getItem() instanceof EmplacementItem item) {
                preview = preview(client, item, new BlockPlaceContext(player, hand, stack, hit));
                hint = preview.allowed() ? Component.translatable("emplaced.beatjapgun.place", client.options.keyUse.getTranslatedKeyMessage())
                        : Component.translatable("emplaced.beatjapgun.blocked");
                return;
            }
        }
        if (player.getMainHandItem().isEmpty() && client.level.getBlockEntity(hit.getBlockPos()) instanceof EmplacementBlockEntity emplacement)
            hint = prompt(client, emplacement);
    }

    @SubscribeEvent public static void extract(ExtractLevelRenderStateEvent event) {
        event.getRenderState().setRenderData(PREVIEW, preview);
    }

    @SubscribeEvent public static void submit(SubmitCustomGeometryEvent event) {
        var state = event.getLevelRenderState();
        var ghost = state.getRenderData(PREVIEW);
        if (ghost != null) ghost.submit(event.getPoseStack(), event.getSubmitNodeCollector(), state.cameraRenderState.pos);
    }

    @SubscribeEvent public static void controls(RenderGuiLayerEvent.Post event) {
        if (hint == null || !VanillaGuiLayers.CROSSHAIR.equals(event.getName())) return;
        var graphics = event.getGuiGraphics();
        int color = preview == null ? 0xFFFFFFFF : preview.allowed() ? 0xFF76FF99 : 0xFFFF7970;
        graphics.centeredText(Minecraft.getInstance().font, hint, graphics.guiWidth() / 2, graphics.guiHeight() / 2 + 16, color);
    }
}
