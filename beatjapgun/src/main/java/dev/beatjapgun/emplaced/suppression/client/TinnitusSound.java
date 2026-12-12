package dev.beatjapgun.emplaced.suppression.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.emplaced.suppression.Tinnitus;
import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.AbstractSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.client.sounds.SoundEngine;
import net.minecraft.client.sounds.SoundManager;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.network.event.RegisterClientPayloadHandlersEvent;
import net.neoforged.neoforge.event.level.LevelEvent;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class TinnitusSound extends AbstractSoundInstance {
    private static @Nullable TinnitusSound current;
    private Tinnitus pulse;
    private int age;
    private float reduction, startVolume, startReduction;

    private TinnitusSound(Tinnitus pulse) {
        super(Tinnitus.TYPE.id(), SoundSource.PLAYERS, SoundInstance.createUnseededRandom());
        this.pulse = pulse;
        relative = looping = true;
        attenuation = Attenuation.NONE;
        volume = 0;
    }

    @Override public boolean canStartSilent() { return true; }

    @SubscribeEvent
    public static void packets(RegisterClientPayloadHandlersEvent event) {
        event.register(Tinnitus.TYPE, (packet, context) -> {
            var client = Minecraft.getInstance();
            if (client.options.getFinalSoundSourceVolume(SoundSource.PLAYERS) == 0) return;
            if (packet.ticks() < 4 || packet.ticks() > 200 || !(packet.volume() > 0 && packet.volume() <= .25F)
                    || !(packet.reduction() >= 0 && packet.reduction() <= .98F)) return;
            var sounds = client.getSoundManager();
            if (current != null && sounds.isActive(current)) current.refresh(packet);
            else {
                var ring = new TinnitusSound(packet);
                if (sounds.play(ring) != SoundEngine.PlayResult.NOT_STARTED) current = ring;
            }
        });
    }

    private void refresh(Tinnitus next) {
        if (pulse.ticks() - age > next.ticks()) return;
        startVolume = volume;
        startReduction = reduction;
        pulse = next;
        age = 0;
    }

    public static float mix(float gain, SoundInstance sound) {
        if (current == null || sound == current || sound.getSource() == SoundSource.UI
                || sound.getSource() == SoundSource.VOICE) return gain;
        return gain * (1 - current.reduction);
    }

    @SubscribeEvent
    public static void tick(ClientTickEvent.Post event) {
        if (current == null) return;
        var client = Minecraft.getInstance();
        var sounds = client.getSoundManager();
        if (client.options.getFinalSoundSourceVolume(SoundSource.PLAYERS) == 0 || !sounds.isActive(current))
            end(sounds);
        else if (!client.isPaused()) current.advance(sounds);
    }

    private void advance(SoundManager sounds) {
        if (++age == pulse.ticks()) {
            end(sounds);
            return;
        }
        float attack = Math.min(1, age / 2F);
        float release = Mth.smoothstep(Math.min(1, (pulse.ticks() - age) / (.65F * pulse.ticks())));
        float nextVolume = Mth.lerp(attack, startVolume, pulse.volume()) * release;
        float nextReduction = Mth.lerp(attack, startReduction, pulse.reduction()) * release;
        if (volume == nextVolume && reduction == nextReduction) return;
        volume = nextVolume;
        reduction = nextReduction;
        sounds.refreshCategoryVolume(SoundSource.MASTER);
    }

    @SubscribeEvent
    public static void unload(LevelEvent.Unload event) {
        if (event.getLevel().isClientSide() && current != null) end(Minecraft.getInstance().getSoundManager());
    }

    private static void end(SoundManager sounds) {
        sounds.stop(current);
        current = null;
        sounds.refreshCategoryVolume(SoundSource.MASTER);
    }
}
