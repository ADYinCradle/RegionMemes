package dev.tides.client;

import com.mojang.blaze3d.platform.InputConstants;
import dev.tides.CombatNet;
import dev.tides.Input;
import dev.tides.Tides;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent;

@EventBusSubscriber(modid = Tides.MOD_ID, value = Dist.CLIENT)
public final class TidesClient {
    private static final KeyMapping DODGE = new KeyMapping("key." + Tides.NAMESPACE + ".dodge",
            InputConstants.KEY_LALT, KeyMapping.Category.GAMEPLAY);

    @SubscribeEvent
    public static void keys(RegisterKeyMappingsEvent event) {
        event.register(DODGE);
    }

    @SubscribeEvent
    public static void tick(ClientTickEvent.Post event) {
        // Vanilla sends movement input before this event, so the server knows the roll direction.
        var client = Minecraft.getInstance();
        var player = client.player;
        while (DODGE.consumeClick()) {
            if (player != null && player.isAlive() && !player.isSpectator() && !player.isSleeping()
                    && !player.isPassenger() && !player.isFallFlying() && !client.isPaused()
                    && client.gui.screen() == null && client.gui.overlay() == null) {
                CombatNet.send(Input.DODGE);
            }
        }
    }
}
