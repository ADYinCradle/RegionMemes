package dev.beatjapgun.armory.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.*;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;
import net.minecraft.server.packs.resources.ResourceManagerReloadListener;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.*;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import com.mojang.blaze3d.platform.InputConstants;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class ArmoryClient {
    private static final KeyMapping RELOAD = new KeyMapping(Armory.RELOAD_KEY, InputConstants.KEY_R, KeyMapping.Category.GAMEPLAY);

    private static final Identifier LENS = Identifier.withDefaultNamespace("textures/misc/spyglass_scope.png");
    private static Player lastShooter;
    private static int lastShotTick;

    @SubscribeEvent public static void keys(RegisterKeyMappingsEvent e) { e.register(RELOAD); }
    @SubscribeEvent public static void menus(RegisterMenuScreensEvent e) { e.register(Armory.MENU.get(), WorkshopScreen::new); }
    @SubscribeEvent public static void drawings(AddClientReloadListenersEvent e) {
        e.addListener(Armory.id("workshop_drawings"), (ResourceManagerReloadListener)WorkshopDrawing::reload);
    }
    @SubscribeEvent public static void tick(ClientTickEvent.Post e) {
        var client = Minecraft.getInstance();
        while (RELOAD.consumeClick()) {
            if (client.player != null && client.gui.screen() == null &&
                    (client.player.getMainHandItem().getItem() instanceof HistoricGun ||
                     client.player.getOffhandItem().getItem() instanceof HistoricGun)) {
                ClientPacketDistributor.sendToServer(Armory.ReloadRequest.INSTANCE);
            }
        }
    }
    private static boolean scoped(ItemStack stack) {
        return stack.getItem() instanceof HistoricGun && GunLoadout.of(stack).has(WorkshopModule.SCOPE);
    }
    private static boolean aiming(Player player) {
        return player != null && player.isUsingItem() && scoped(player.getUseItem());
    }
    private static boolean hasScopedControls(Minecraft client) {
        var player = client.player;
        return client.gui.screen() == null && player != null && !player.isSpectator()
                && (player.isUsingItem() ? aiming(player) : scoped(player.getMainHandItem()));
    }
    private static void attack(Minecraft client) {
        var player = client.player;
        var stack = player.isUsingItem() ? player.getUseItem() : player.getMainHandItem();
        if ((player == lastShooter && player.tickCount == lastShotTick) || player.getCooldowns().isOnCooldown(stack)
                || GunLoadout.of(stack).rounds() == 0) return;
        ClientPacketDistributor.sendToServer(Armory.ScopedShot.INSTANCE);
        lastShooter = player;
        lastShotTick = player.tickCount;
    }

    @SubscribeEvent public static void attackKey(InputEvent.InteractionKeyMappingTriggered event) {
        var client = Minecraft.getInstance();
        if (event.isAttack() && hasScopedControls(client)) {
            event.setSwingHand(false);
            event.setCanceled(true);
            attack(client);
        }
    }

    @SubscribeEvent public static void heldAttack(ClientTickEvent.Pre event) {
        var client = Minecraft.getInstance();
        if (client.player == null) lastShooter = null;
        if (!hasScopedControls(client)) return;
        var key = client.options.keyAttack;
        // Vanilla drains pending attack clicks while using an item (including aiming).
        boolean tapped = false;
        if (aiming(client.player)) while (key.consumeClick()) tapped = true;
        if (tapped || key.isDown()) attack(client);
    }

    @SubscribeEvent public static void zoom(ComputeFovModifierEvent e) {
        if (aiming(e.getPlayer())) e.setNewFovModifier(e.getNewFovModifier() * .55F);
    }
    @SubscribeEvent public static void scopedHands(RenderHandEvent event) {
        if (aiming(Minecraft.getInstance().player)) event.setCanceled(true);
    }
    @SubscribeEvent public static void reticle(RenderGuiLayerEvent.Pre event) {
        var client = Minecraft.getInstance();
        if (!VanillaGuiLayers.CROSSHAIR.equals(event.getName()) || !client.options.getCameraType().isFirstPerson()
                || !aiming(client.player)) return;
        event.setCanceled(true);
        var g = event.getGuiGraphics();
        int w = g.guiWidth(), h = g.guiHeight(), size = Math.min(w, h);
        int x = (w-size)/2, y = (h-size)/2, cx = w/2, cy = h/2;
        g.fill(0, 0, x, h, 0xff000000);
        g.fill(x+size, 0, w, h, 0xff000000);
        g.fill(x, 0, x+size, y, 0xff000000);
        g.fill(x, y+size, x+size, h, 0xff000000);
        g.blit(RenderPipelines.GUI_TEXTURED, LENS, x, y, 0, 0, size, size, 256, 256, 256, 256);
        int reach = size / 5, ink = 0xcc17201e;
        g.fill(cx-reach, cy, cx-3, cy+1, ink);
        g.fill(cx+4, cy, cx+reach, cy+1, ink);
        g.fill(cx, cy-reach, cx+1, cy-3, ink);
        g.fill(cx, cy+4, cx+1, cy+reach, ink);
        g.fill(cx, cy, cx+1, cy+1, 0xffed5c50);
    }
}
