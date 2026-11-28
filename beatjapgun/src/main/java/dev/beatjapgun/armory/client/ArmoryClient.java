package dev.beatjapgun.armory.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.*;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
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
    @SubscribeEvent public static void zoom(ComputeFovModifierEvent e) {
        var player = e.getPlayer();
        var stack = player.getMainHandItem();
        if (player.isShiftKeyDown() && stack.getItem() instanceof HistoricGun &&
                GunLoadout.of(stack).modules().contains(WorkshopModule.SCOPE)) {
            e.setNewFovModifier(e.getNewFovModifier() * .55F);
        }
    }
}
