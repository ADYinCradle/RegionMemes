package dev.beatjapgun.armory.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.*;
import dev.beatjapgun.industry.MaterialTier;
import java.util.ArrayDeque;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.EntityHitResult;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;
import net.minecraft.server.packs.resources.ResourceManagerReloadListener;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.*;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import net.neoforged.neoforge.client.network.event.RegisterClientPayloadHandlersEvent;
import com.mojang.blaze3d.platform.InputConstants;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class ArmoryClient {
    private static final KeyMapping RELOAD = new KeyMapping(Armory.RELOAD_KEY, InputConstants.KEY_R, KeyMapping.Category.GAMEPLAY);
    private static final KeyMapping MELEE = new KeyMapping(Armory.MELEE_KEY, InputConstants.KEY_V, KeyMapping.Category.GAMEPLAY);
    private static final int RECOIL_RECOVERY_TICKS = 6;
    private record Recovery(float pitch, float yaw, int ticks) {}
    private static final ArrayDeque<Recovery> RECOIL = new ArrayDeque<>();
    private static Player localPlayer;
    private static HistoricGun.RaiseDelay raise;
    private static WeaponBody lastGun;
    private static boolean attackTapped, sprintBeforeInput;
    private static int nextRequestTick, steadyTicks, outOfRange, ammoTicks;

    @SubscribeEvent public static void keys(RegisterKeyMappingsEvent e) { e.register(RELOAD); e.register(MELEE); }
    @SubscribeEvent public static void menus(RegisterMenuScreensEvent e) { e.register(Armory.MENU.get(), WorkshopScreen::new); }
    @SubscribeEvent public static void drawings(AddClientReloadListenersEvent e) {
        e.addListener(Armory.id("workshop_drawings"), (ResourceManagerReloadListener)WorkshopDrawing::reload);
    }
    @SubscribeEvent public static void packets(RegisterClientPayloadHandlersEvent e) {
        e.register(Armory.ShotRecoil.TYPE, (packet, context) -> {
            if (context.player() == localPlayer && localPlayer != null) recoil(localPlayer, packet);
        });
    }

    private static boolean controlsActive(Minecraft client) {
        var player = client.player;
        return client.gui.screen() == null && player != null && player.isAlive() && !player.isSpectator()
                && HistoricGun.heldGunHand(player) != null;
    }

    @SubscribeEvent public static void beforeInput(ClientTickEvent.Pre e) {
        var client = Minecraft.getInstance();
        if (client.player != localPlayer) {
            localPlayer = client.player;
            raise = new HistoricGun.RaiseDelay();
            lastGun = null;
            RECOIL.clear();
            steadyTicks = 0;
            outOfRange = 0;
            ammoTicks = 0;
        }
        if (ammoTicks > 0) ammoTicks--;
        attackTapped = false;
        sprintBeforeInput = false;
        if (!controlsActive(client)) return;
        // Vanilla drains attack clicks when a player is already using an item.
        while (client.options.keyAttack.consumeClick()) attackTapped = true;
        sprintBeforeInput = client.player.isSprinting();
        if (client.gameMode.isDestroying()) client.gameMode.stopDestroyBlock();
    }

    @SubscribeEvent public static void attackKey(InputEvent.InteractionKeyMappingTriggered event) {
        if (event.isAttack() && controlsActive(Minecraft.getInstance())) {
            event.setSwingHand(false);
            event.setCanceled(true);
        }
    }

    @SubscribeEvent public static void afterInput(ClientTickEvent.Post e) {
        var client = Minecraft.getInstance();
        var player = client.player;
        boolean raised = false;
        if (player != null && player == localPlayer) {
            recoverRecoil(player);
            raised = raise.ready(player);
        }
        boolean active = controlsActive(client);
        while (RELOAD.consumeClick()) {
            if (active) ClientPacketDistributor.sendToServer(Armory.ReloadRequest.INSTANCE);
        }
        while (MELEE.consumeClick()) {
            if (active) ClientPacketDistributor.sendToServer(Armory.MeleeRequest.INSTANCE);
        }
        if (!active) {
            steadyTicks = 0;
            outOfRange = 0;
            return;
        }
        updateAim(client);
        var hand = HistoricGun.heldGunHand(player);
        var stack = player.getItemInHand(hand);
        var gun = (HistoricGun) stack.getItem();
        var load = GunLoadout.of(stack);
        boolean canContinue = load.rounds() > 0 || (load.has(WorkshopModule.QUICK_RELEASE)
                && Armory.hasReserve(player, stack));
        if (attackTapped || (gun.body.type.automatic && client.options.keyAttack.isDown() && canContinue)) {
            if ((hand == InteractionHand.MAIN_HAND && !raised) || !HistoricGun.canFire(player, gun.body)
                    || (gun.body == lastGun && player.tickCount < nextRequestTick)) return;
            boolean stoppedSprint = load.rounds() > 0 && (sprintBeforeInput || player.isSprinting());
            if (stoppedSprint) player.setSprinting(false);
            int slot = hand == InteractionHand.MAIN_HAND ? player.getInventory().getSelectedSlot() : -1;
            ClientPacketDistributor.sendToServer(new Armory.FireRequest(slot, player.getXRot(), player.getYRot(), stoppedSprint));
            lastGun = gun.body;
            nextRequestTick = player.tickCount + gun.body.interval;
        }
    }

    private static void updateAim(Minecraft client) {
        var player = client.player;
        int previous = steadyTicks;
        steadyTicks = HistoricGun.canSteady(player) ? Math.min(player.getTicksUsingItem(), steadyTicks + 1) : 0;
        if (steadyTicks == HistoricGun.STEADY_TICKS && previous < steadyTicks)
            player.playSound(SoundEvents.PLAYER_BREATH, .25F, .85F);
        outOfRange = 0;
        var stack = player.getUseItem();
        if (!HistoricGun.isAiming(player)) return;
        var gun = (HistoricGun) stack.getItem();
        double range = GunLoadout.of(stack).range(gun.body, stack);
        var eye = player.getEyePosition();
        var hit = GunCombat.trace(player, eye, player.getLookAngle(), Math.max(range, client.options.getEffectiveRenderDistance() * 16.0));
        if (hit instanceof EntityHitResult) {
            double distance = eye.distanceTo(hit.getLocation());
            if (distance > range) outOfRange = (int) Math.round(distance);
        }
    }

    private static void recoil(Player player, Armory.ShotRecoil shot) {
        float before = player.getXRot();
        float yaw = (2 * player.getRandom().nextFloat() - 1) * shot.yawLimit();
        player.setXRot(Mth.clamp(before - shot.pitch(), -90, 90));
        player.setYRot(player.getYRot() + yaw);
        RECOIL.addLast(new Recovery((before - player.getXRot()) * .7F / RECOIL_RECOVERY_TICKS,
                -yaw * .7F / RECOIL_RECOVERY_TICKS, RECOIL_RECOVERY_TICKS));
        steadyTicks = 0;
    }

    private static void recoverRecoil(Player player) {
        for (int i = RECOIL.size(); i > 0; i--) {
            var recovery = RECOIL.removeFirst();
            player.setXRot(Mth.clamp(player.getXRot() + recovery.pitch(), -90, 90));
            player.setYRot(player.getYRot() + recovery.yaw());
            if (recovery.ticks() > 1) RECOIL.addLast(new Recovery(recovery.pitch(), recovery.yaw(), recovery.ticks() - 1));
        }
    }

    @SubscribeEvent public static void zoom(ComputeFovModifierEvent e) {
        var player = e.getPlayer();
        if (!HistoricGun.isAiming(player)) return;
        var gun = player.getUseItem();
        var load = GunLoadout.of(gun);
        float base = e.getNewFovModifier();
        float target = base / (load.has(WorkshopModule.SCOPE) ? 4F : 1.2F);
        double time = load.aimTimeMultiplier(MaterialTier.of(gun));
        if (time < 1) {
            // The camera halves the remaining FOV gap each tick. Adjust its target for the faster curve.
            double step = Math.pow(.5, 1 / time);
            target += (float)((base - target) * (2 * step - 1) * Math.pow(step, player.getTicksUsingItem()));
        }
        e.setNewFovModifier(target);
    }
    @SubscribeEvent public static void scopedHands(RenderHandEvent event) {
        var player = Minecraft.getInstance().player;
        if (player != null && HistoricGun.isAiming(player) && GunLoadout.of(player.getUseItem()).has(WorkshopModule.SCOPE))
            event.setCanceled(true);
    }
    // The vanilla action bar keeps the previous stack's count for three seconds after a switch.
    @SubscribeEvent public static void ammoMessage(ClientChatReceivedEvent.System event) {
        if (!event.isOverlay()) return;
        ammoTicks = 0;
        var client = Minecraft.getInstance();
        if (client.options.getCameraType().isFirstPerson()
                && event.getMessage().getContents() instanceof TranslatableContents text
                && text.getKey().equals("armory.beatjapgun.ammo_count")) {
            event.setCanceled(true);
            client.gui.hud.setOverlayMessage(Component.empty(), false);
            client.getNarrator().saySystemQueued(event.getMessage());
            ammoTicks = 60;
        }
    }

    @SubscribeEvent public static void reticle(RenderGuiLayerEvent.Pre event) {
        if (!VanillaGuiLayers.CROSSHAIR.equals(event.getName())) return;
        var client = Minecraft.getInstance();
        if (!AimOverlay.visible(client)) return;
        var player = client.player;
        boolean aiming = HistoricGun.isAiming(player);
        if (!aiming && ammoTicks == 0) return;
        var hand = HistoricGun.heldGunHand(player);
        if (hand == null) return;
        var stack = player.getItemInHand(hand);
        var load = GunLoadout.of(stack);
        var graphics = event.getGuiGraphics();
        if (aiming) {
            event.setCanceled(true);
            AimOverlay.hand(graphics, load.has(WorkshopModule.SCOPE), steadyTicks >= HistoricGun.STEADY_TICKS, outOfRange);
        }
        var count = Component.translatable("armory.beatjapgun.ammo_count", load.rounds(),
                load.capacity(((HistoricGun) stack.getItem()).body, stack));
        AimOverlay.line(graphics, client.font, count.getVisualOrderText(), graphics.guiHeight() - 86, 0xFFFFFFFF);
    }
}
