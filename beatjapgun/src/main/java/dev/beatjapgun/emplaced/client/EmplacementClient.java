package dev.beatjapgun.emplaced.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.QuadInstance;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.HistoricGun;
import dev.beatjapgun.emplaced.EmplacementAim;
import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import dev.beatjapgun.emplaced.EmplacementConfig;
import dev.beatjapgun.emplaced.EmplacementItem;
import dev.beatjapgun.emplaced.EmplacementSeat;
import dev.beatjapgun.emplaced.Emplacements;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.block.dispatch.BlockStateModelPart;
import net.minecraft.client.renderer.entity.NoopRenderer;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.util.RandomSource;
import net.minecraft.util.context.ContextKey;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.ComputeFovModifierEvent;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.neoforged.neoforge.client.event.ExtractLevelRenderStateEvent;
import net.neoforged.neoforge.client.event.InputEvent;
import net.neoforged.neoforge.client.event.ModelEvent;
import net.neoforged.neoforge.client.event.RenderGuiLayerEvent;
import net.neoforged.neoforge.client.event.RenderHandEvent;
import net.neoforged.neoforge.client.event.SubmitCustomGeometryEvent;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class EmplacementClient {
    private static final ContextKey<Preview> PREVIEW = new ContextKey<>(Armory.id("emplacement_preview"));
    private static @Nullable Preview preview;
    private static @Nullable Component hint;
    private static boolean tapped, restoreAttack;
    private static int activeSeat = -1, nextRequest;

    @SubscribeEvent public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(Emplacements.SEAT.get(), NoopRenderer::new);
        event.registerBlockEntityRenderer(Emplacements.TYPE.get(), context -> new EmplacementRenderer());
    }

    @SubscribeEvent public static void models(ModelEvent.RegisterStandalone event) { EmplacementRenderer.models(event); }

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

    private static boolean seated(Minecraft client) {
        return client.player != null && client.player.getVehicle() instanceof EmplacementSeat;
    }

    @SubscribeEvent(priority = EventPriority.HIGHEST)
    public static void input(ClientTickEvent.Pre event) {
        tapped = false;
        var client = Minecraft.getInstance();
        if (!seated(client) || client.gui.screen() != null) return;
        while (client.options.keyAttack.consumeClick()) tapped = true;
        var reload = KeyMapping.get(Armory.RELOAD_KEY);
        while (reload.consumeClick())
            ClientPacketDistributor.sendToServer(new Emplacements.Control(client.player.getVehicle().getId(), true));
        if (client.gameMode.isDestroying()) client.gameMode.stopDestroyBlock();
    }

    @SubscribeEvent public static void clicks(InputEvent.InteractionKeyMappingTriggered event) {
        if ((event.isAttack() || event.isUseItem()) && seated(Minecraft.getInstance())) {
            event.setSwingHand(false);
            event.setCanceled(true);
        }
    }

    @SubscribeEvent public static void zoom(ComputeFovModifierEvent event) {
        var client = Minecraft.getInstance();
        if (seated(client) && event.getPlayer() == client.player && client.options.keyUse.isDown() && client.gui.screen() == null)
            event.setNewFovModifier(event.getNewFovModifier() / EmplacementConfig.ZOOM.get().floatValue());
    }

    @SubscribeEvent public static void hands(RenderHandEvent event) {
        if (seated(Minecraft.getInstance())) event.setCanceled(true);
    }

    private static Component status(EmplacementBlockEntity station, EmplacementAim aim) {
        var state = station.reloading() ? Component.translatable("emplaced.beatjapgun.loading")
                : station.rounds() == 0 ? Component.translatable("emplaced.beatjapgun.reload", Component.keybind(Armory.RELOAD_KEY))
                : Component.translatable(station.cycling() ? "emplaced.beatjapgun.wait" : "emplaced.beatjapgun.ready");
        var distance = aim.valid() ? Component.translatable("emplaced.beatjapgun.distance", Math.round(aim.distance())) : aim.message();
        return Component.translatable("emplaced.beatjapgun.status", station.rounds(), distance, state);
    }

    @SubscribeEvent(priority = EventPriority.HIGHEST)
    public static void tick(ClientTickEvent.Post event) {
        preview = null;
        hint = null;
        var client = Minecraft.getInstance();
        var player = client.player;
        if (player == null || !player.isAlive() || player.isSpectator() || client.gui.screen() != null) return;
        if (player.getVehicle() instanceof EmplacementSeat seat) {
            if (seat.getId() != activeSeat) {
                activeSeat = seat.getId();
                nextRequest = 0;
            }
            // Keep a held attack from also reaching the handheld automatic control this tick.
            boolean held = client.options.keyAttack.isDown();
            restoreAttack = held && HistoricGun.heldGunHand(player) != null;
            if (restoreAttack) client.options.keyAttack.setDown(client.options.toggleAttack().get());
            if (!(client.level.getBlockEntity(seat.blockPosition()) instanceof EmplacementBlockEntity station)) return;
            var aim = EmplacementAim.trace(player, station);
            hint = status(station, aim);
            if (!aim.valid()) return;
            if (client.options.keyUse.isDown() && player.tickCount % 4 == 0) {
                for (int i = 0; i < aim.arc().size(); i += 2) {
                    var point = aim.arc().get(i);
                    client.level.addParticle(ParticleTypes.END_ROD, point.x, point.y, point.z, 0, 0, 0);
                }
            }
            if ((tapped || held && !station.kind.indirect()) && station.rounds() > 0
                    && player.tickCount >= nextRequest && !client.options.keyShift.isDown()) {
                ClientPacketDistributor.sendToServer(new Emplacements.Control(activeSeat, false));
                nextRequest = player.tickCount + station.kind.interval();
            }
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
        if (client.level.getBlockEntity(hit.getBlockPos()) instanceof EmplacementBlockEntity emplacement) {
            if (player.getMainHandItem().isEmpty()) hint = prompt(client, emplacement);
            else if (emplacement.occupied() && player.getMainHandItem().is(emplacement.kind.ammo()))
                hint = Component.translatable("emplaced.beatjapgun.assist", client.options.keyUse.getTranslatedKeyMessage());
        }
    }

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void release(ClientTickEvent.Post event) {
        if (restoreAttack) {
            Minecraft.getInstance().options.keyAttack.setDown(true);
            restoreAttack = false;
        }
    }

    @SubscribeEvent public static void extract(ExtractLevelRenderStateEvent event) {
        event.getRenderState().setRenderData(PREVIEW, preview);
    }

    @SubscribeEvent public static void submit(SubmitCustomGeometryEvent event) {
        var state = event.getLevelRenderState();
        var ghost = state.getRenderData(PREVIEW);
        if (ghost != null) ghost.submit(event.getPoseStack(), event.getSubmitNodeCollector(), state.cameraRenderState.pos);
    }

    public static List<FormattedCharSequence> lines(Minecraft client, Component message, int width) {
        return client.font.split(message, width - 24);
    }

    @SubscribeEvent public static void controls(RenderGuiLayerEvent.Post event) {
        if (hint == null || !VanillaGuiLayers.CROSSHAIR.equals(event.getName())) return;
        var client = Minecraft.getInstance();
        if (client.gui.hud.isHidden()) return;
        var graphics = event.getGuiGraphics();
        int color = preview == null ? 0xFFFFFFFF : preview.allowed() ? 0xFF76FF99 : 0xFFFF7970;
        var lines = lines(client, hint, graphics.guiWidth());
        int lineHeight = client.font.lineHeight + 1;
        int y = seated(client) ? graphics.guiHeight() - 84 - (lines.size() - 1) * lineHeight : graphics.guiHeight() / 2 + 16;
        for (var line : lines) {
            graphics.centeredText(client.font, line, graphics.guiWidth() / 2, y, color);
            y += lineHeight;
        }
    }
}
