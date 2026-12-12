package dev.beatjapgun.emplaced.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.emplaced.CannonShake;
import dev.beatjapgun.emplaced.EmplacementConfig;
import net.minecraft.client.Minecraft;
import net.minecraft.util.Util;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ViewportEvent;
import net.neoforged.neoforge.client.network.event.RegisterClientPayloadHandlersEvent;
import net.neoforged.neoforge.event.level.LevelEvent;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class CannonShakeClient {
    private static long start;
    private static double peak;

    @SubscribeEvent public static void packets(RegisterClientPayloadHandlersEvent event) {
        event.register(CannonShake.TYPE, (packet, context) -> {
            if (!(packet.degrees() > 0 && packet.degrees() <= 5)) return;
            double next = packet.degrees() * EmplacementConfig.LOCAL_SHAKE.get();
            long now = Util.getMillis();
            if (next > amplitude(now - start)) {
                start = now;
                peak = next;
            }
        });
    }

    private static double amplitude(long elapsed) {
        double remaining = Math.max(0, 1 - elapsed / 450.0);
        return peak * remaining * remaining;
    }

    @SubscribeEvent public static void shake(ViewportEvent.ComputeCameraAngles event) {
        if (peak == 0 || event.getCamera().entity() != Minecraft.getInstance().player) return;
        long elapsed = Util.getMillis() - start;
        double strength = amplitude(elapsed);
        if (strength == 0) {
            peak = 0;
            return;
        }
        double phase = elapsed * (2 * Math.PI / 1000);
        event.setPitch(event.getPitch() - (float) (strength * Math.cos(phase * 6)));
        event.setYaw(event.getYaw() + (float) (strength * .48 * Math.sin(phase * 4.5)));
        event.setRoll(event.getRoll() + (float) (strength * .32 * Math.sin(phase * 7)));
    }

    @SubscribeEvent public static void unload(LevelEvent.Unload event) {
        if (event.getLevel().isClientSide()) peak = 0;
    }
}
