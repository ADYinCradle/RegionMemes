package dev.beatjapgun.emplaced.client;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.client.AimOverlay;
import dev.beatjapgun.emplaced.EmplacementAim;
import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import dev.beatjapgun.emplaced.EmplacementConfig;
import dev.beatjapgun.emplaced.EmplacementCrew;
import dev.beatjapgun.emplaced.EmplacementItem;
import dev.beatjapgun.emplaced.EmplacementPart;
import dev.beatjapgun.emplaced.EmplacementSeat;
import dev.beatjapgun.emplaced.Emplacements;
import java.util.List;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.NoopRenderer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.util.context.ContextKey;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec2;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.capabilities.BlockCapability;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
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
    private record Mounted(EmplacementSeat seat, EmplacementConfig.Kind kind, EmplacementAim aim, Component status) {}
    private static @Nullable Mounted mounted;
    private static boolean tapped;
    private static int activeSeat = -1, nextRequest;

    @SubscribeEvent public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(Emplacements.SEAT.get(), NoopRenderer::new);
        event.registerBlockEntityRenderer(Emplacements.TYPE.get(), context -> new EmplacementRenderer());
    }

    @SubscribeEvent public static void models(ModelEvent.RegisterStandalone event) { EmplacementModel.register(event); }

    @SubscribeEvent public static void crewFacing(RegisterCapabilitiesEvent event) {
        var facing = BlockCapability.create(Armory.id("crew_facing"), Vec2.class, Float.class);
        event.registerBlockEntity(facing, Emplacements.TYPE.get(), CrewFacing::sample);
    }

    public record Preview(BlockPos pos, boolean allowed, EmplacementModel.Pose pose, int setupTicks) {
        public void submit(PoseStack poses, SubmitNodeCollector submits, Vec3 camera) {
            poses.pushPose();
            poses.translate(pos.getX() - camera.x, pos.getY() - camera.y, pos.getZ() - camera.z);
            pose.submit(poses, submits, LightCoordsUtil.FULL_BRIGHT, allowed ? 0xAA54FF85 : 0xAAFF4940);
            poses.popPose();
        }
    }

    public static Preview preview(EmplacementItem item, BlockPlaceContext context) {
        var state = item.getBlock().getStateForPlacement(context);
        var stack = context.getItemInHand();
        var kind = EmplacementConfig.Kind.of(state);
        var model = EmplacementModel.of(kind, stack.get(DataComponents.ITEM_MODEL));
        var pose = model.rest(state.getValue(HorizontalDirectionalBlock.FACING), stack.getOrDefault(Emplacements.ROUNDS.get(), 0) > 0);
        return new Preview(context.getClickedPos(), item.canDeploy(context, state), pose, kind.deployTicks());
    }

    private static String seconds(int ticks) {
        return ticks % 20 == 0 ? Integer.toString(ticks / 20) : Double.toString(ticks / 20.0);
    }

    public static Component prompt(Minecraft client, EmplacementBlockEntity emplacement) {
        if (!emplacement.ready()) return Component.translatable("emplaced.beatjapgun.deploying");
        if (emplacement.assisted()) return Component.translatable("emplaced.beatjapgun.crew.full");
        if (EmplacementCrew.selecting(client.player))
            return Component.translatable(emplacement.occupied() ? "emplaced.beatjapgun.crew.assist" : "emplaced.beatjapgun.crew.assign",
                    client.options.keyUse.getTranslatedKeyMessage());
        if (emplacement.guarded()) return Component.translatable("emplaced.beatjapgun.crew.guarded");
        if (emplacement.occupied()) return Component.translatable("emplaced.beatjapgun.occupied");
        return Component.translatable("emplaced.beatjapgun.enter", client.options.keyUse.getTranslatedKeyMessage(),
                client.options.keyShift.getTranslatedKeyMessage(), seconds(EmplacementConfig.PACK.get()));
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
        mounted = null;
        var client = Minecraft.getInstance();
        var player = client.player;
        if (player == null || !player.isAlive() || player.isSpectator() || client.gui.screen() != null) return;
        if (player.getVehicle() instanceof EmplacementSeat seat) {
            if (seat.getId() != activeSeat) {
                activeSeat = seat.getId();
                nextRequest = 0;
            }
            boolean held = client.options.keyAttack.isDown();
            if (!(client.level.getBlockEntity(seat.blockPosition()) instanceof EmplacementBlockEntity station)) return;
            var aim = EmplacementAim.trace(player, station);
            mounted = new Mounted(seat, station.kind, aim, status(station, aim));
            if (!aim.valid()) return;
            if (client.options.keyUse.isDown() && player.tickCount % 4 == 0) {
                for (int i = 0; i < aim.arc().size(); i += 2) {
                    var point = aim.arc().get(i);
                    client.level.addParticle(ParticleTypes.END_ROD, point.x, point.y, point.z, 0, 0, 0);
                }
            }
            if ((tapped || held && station.kind.machineGun()) && station.rounds() > 0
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
                preview = preview(item, new BlockPlaceContext(player, hand, stack, hit));
                hint = preview.allowed() ? Component.translatable("emplaced.beatjapgun.place",
                        client.options.keyUse.getTranslatedKeyMessage(), seconds(preview.setupTicks()))
                        : Component.translatable("emplaced.beatjapgun.blocked");
                return;
            }
        }
        var emplacement = EmplacementPart.stationAt(client.level, hit.getBlockPos());
        if (emplacement != null) {
            if (player.getMainHandItem().isEmpty()) hint = prompt(client, emplacement);
            else if (emplacement.occupied() && !emplacement.guarded() && player.getMainHandItem().is(emplacement.kind.ammo()))
                hint = Component.translatable("emplaced.beatjapgun.assist", client.options.keyUse.getTranslatedKeyMessage());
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

    @SubscribeEvent public static void sights(RenderGuiLayerEvent.Pre event) {
        if (mounted == null || !VanillaGuiLayers.CROSSHAIR.equals(event.getName())) return;
        var client = Minecraft.getInstance();
        if (!AimOverlay.visible(client) || client.player.getVehicle() != mounted.seat) return;
        if (!mounted.kind.indirect()) event.setCanceled(true);
        var g = event.getGuiGraphics();
        AimOverlay.mounted(g, mounted.kind, mounted.aim);
        var lines = lines(client, mounted.status, g.guiWidth());
        int step = client.font.lineHeight + 2;
        int y = Math.max(g.guiHeight() / 2 + 29, g.guiHeight() - 84 - (lines.size() - 1) * step);
        for (var line : lines) {
            AimOverlay.line(g, client.font, line, y, 0xFFFFFFFF);
            y += step;
        }
    }

    @SubscribeEvent public static void controls(RenderGuiLayerEvent.Post event) {
        if (hint == null || !VanillaGuiLayers.CROSSHAIR.equals(event.getName())) return;
        var client = Minecraft.getInstance();
        if (client.gui.hud.isHidden() || client.gui.screen() != null || seated(client)) return;
        var graphics = event.getGuiGraphics();
        int color = preview == null ? 0xFFFFFFFF : preview.allowed() ? 0xFF76FF99 : 0xFFFF7970;
        var lines = lines(client, hint, graphics.guiWidth());
        int lineHeight = client.font.lineHeight + 1;
        int y = graphics.guiHeight() / 2 + 16;
        for (var line : lines) {
            graphics.centeredText(client.font, line, graphics.guiWidth() / 2, y, color);
            y += lineHeight;
        }
    }
}
