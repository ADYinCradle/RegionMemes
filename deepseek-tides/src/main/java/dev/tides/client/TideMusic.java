package dev.tides.client;

import dev.tides.Move;
import dev.tides.Tides;
import dev.tides.WhaleEmpress;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.Arrays;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.atomic.AtomicInteger;
import javax.sound.sampled.AudioFormat;
import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.AbstractTickableSoundInstance;
import net.minecraft.client.resources.sounds.Sound;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.client.sounds.AudioStream;
import net.minecraft.client.sounds.SoundBufferLibrary;
import net.minecraft.client.sounds.SoundEngine;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.SelectMusicEvent;
import net.neoforged.neoforge.client.event.sound.PlaySoundEvent;
import net.neoforged.neoforge.client.event.sound.PlayStreamingSourceEvent;

/** One stereo output channel. The three arrangements advance together, including silent parts. */
@EventBusSubscriber(modid = Tides.MOD_ID, value = Dist.CLIENT)
public final class TideMusic {
    private static final Identifier SEA = id("still_sea");
    private static final String[] MOVEMENTS = {"low_tide", "sky_tide", "abyss"};
    private static final AtomicInteger CHANNELS = new AtomicInteger();
    private static Score score;
    private static int retry;
    private static int prelude;
    private static int scanDelay;
    private static WhaleEmpress tracked;

    private TideMusic() {}

    private static Identifier id(String path) {
        return Identifier.fromNamespaceAndPath(Tides.MOD_ID, path);
    }

    public static int playingPhase() {
        return score != null && score.started && !score.isStopped() ? score.audible : 0;
    }

    public static int activeStreams() { return CHANNELS.get(); }

    private static int encounter(Minecraft mc) {
        var p = mc.player;
        if (mc.level == null || p == null || !p.isAlive() || p.isSpectator()) return 0;
        if (tracked != null && tracked.level() == mc.level && tracked.isAlive()
                && tracked.distanceToSqr(p) <= 64 * 64) return tracked.phase();
        // Do not search a large volume every tick during ordinary play.
        if (scanDelay > 0) { scanDelay--; return 0; }
        boolean court = mc.level.dimension().identifier().equals(SEA);
        WhaleEmpress nearest = null;
        for (var boss : mc.level.getEntitiesOfClass(WhaleEmpress.class, p.getBoundingBox().inflate(64))) {
            if (!boss.isAlive() || boss.distanceToSqr(p) > 64 * 64) continue;
            if (!court && !p.isCreative() && boss.move() == Move.IDLE) continue;
            if (nearest == null || boss.distanceToSqr(p) < nearest.distanceToSqr(p)) nearest = boss;
        }
        if (nearest == null) { scanDelay = 7; return 0; }
        tracked = nearest;
        return nearest.phase();
    }

    private static void restoreGain(Minecraft mc) {
        if (prelude == 0) return;
        mc.getSoundManager().updateCategoryVolume(SoundSource.MUSIC, mc.getMusicVolume());
        prelude = 0;
    }

    @SubscribeEvent
    public static void tick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        var manager = mc.getSoundManager();
        if (score != null && (score.isStopped() || !manager.isActive(score) || score.failed)) {
            if (score.failed) retry = 100;
            score.finish();
            manager.stop(score);
            score = null;
        }
        int phase = encounter(mc);
        if (phase == 0) {
            tracked = null;
            restoreGain(mc);
        }
        if (score != null) {
            score.fading = phase == 0;
            if (!score.fading) score.requested = phase;
            return;
        }
        if (retry > 0) { retry--; return; }
        if (phase == 0 || CHANNELS.get() != 0) return;
        // Only fade an existing MusicManager selection. This is the transient music bus gain,
        // independent of the user's sliders and of every effects category.
        if (prelude < 8 && mc.getMusicManager().getCurrentMusicTranslationKey() != null) {
            manager.updateCategoryVolume(SoundSource.MUSIC, mc.getMusicVolume() * (1 - ++prelude / 8F));
            return;
        }
        var next = new Score(phase);
        if (manager.play(next) == SoundEngine.PlayResult.NOT_STARTED) {
            restoreGain(mc);
            retry = 40;
            return;
        }
        score = next;
        mc.getMusicManager().stopPlaying();
        restoreGain(mc);
    }

    @SubscribeEvent(priority = EventPriority.LOWEST, receiveCanceled = true)
    public static void select(SelectMusicEvent event) {
        // A null selection also makes MusicManager re-evaluate immediately when the fade ends.
        if (score != null) event.overrideMusic(null);
    }

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void preventOverlap(PlaySoundEvent event) {
        // GovernanceBgm also listens at LOWEST and receives cancelled selections. Preserve its
        // chosen track regardless of handler order, but defer its playback until we release music.
        var sound = event.getSound();
        if (score != null && sound != null && sound.getSource() == SoundSource.MUSIC
                && sound.getIdentifier().getNamespace().equals("governance_bgm")) event.setSound(null);
    }

    @SubscribeEvent
    public static void disconnected(ClientPlayerNetworkEvent.LoggingOut event) {
        restoreGain(Minecraft.getInstance());
        if (score != null) {
            score.finish();
            Minecraft.getInstance().getSoundManager().stop(score);
            score = null;
        }
        retry = 0;
        scanDelay = 0;
        tracked = null;
    }

    @SubscribeEvent
    public static void started(PlayStreamingSourceEvent event) {
        // Runs on the sound thread, after OpenAL has received the first four buffers.
        if (event.getSound() instanceof Score music) {
            if (music.retired) event.getChannel().stop();
            else if (event.getChannel().playing()) {
                CHANNELS.incrementAndGet();
                music.started = true;
            }
        }
    }

    private static final class Score extends AbstractTickableSoundInstance {
        volatile int requested, audible;
        volatile boolean started, retired, failed;
        boolean fading;

        Score(int phase) {
            super(SoundEvent.createVariableRangeEvent(id("music." + MOVEMENTS[phase - 1])),
                    SoundSource.MUSIC, SoundInstance.createUnseededRandom());
            requested = phase;
            relative = looping = true;
            attenuation = SoundInstance.Attenuation.NONE;
            volume = 0;
        }

        @Override
        public void tick() {
            if (fading) {
                volume = Math.max(0, volume - 0.1F);
                if (volume == 0) finish();
            } else if (started) {
                // Leave room for the guard, charged strike and boss cues at full music volume.
                volume = Math.min(.68F, volume + .055F);
            }
        }

        void finish() {
            retired = true;
            stop();
        }

        @Override
        public CompletableFuture<AudioStream> getStream(SoundBufferLibrary library, Sound sound, boolean looping) {
            var parts = Arrays.stream(MOVEMENTS)
                    .map(name -> library.getStream(id("sounds/music/" + name + ".ogg"), true)).toList();
            return CompletableFuture.allOf(parts.toArray(CompletableFuture[]::new))
                    .<AudioStream>thenApply(ignored -> {
                        var streams = parts.stream().map(CompletableFuture::join).toArray(AudioStream[]::new);
                        return new Mix(this, streams);
                    }).whenComplete((stream, error) -> {
                        if (error != null) {
                            failed = true;
                            parts.forEach(part -> part.thenAccept(Mix::closePart));
                        }
                    });
        }
    }

    private static final class Mix implements AudioStream {
        private final Score owner;
        private final AudioStream[] parts;
        private final ByteBuffer[] pcm = new ByteBuffer[3];
        private final float[] gains = new float[3];
        private final int[] queued = new int[4];
        private int cursor;

        Mix(Score owner, AudioStream[] parts) {
            this.owner = owner;
            this.parts = parts;
            for (var part : parts) {
                if (!part.getFormat().matches(getFormat()) || part.getFormat().getChannels() != 2
                        || part.getFormat().getSampleSizeInBits() != 16) {
                    throw new IllegalArgumentException("Tide movements must share a 16-bit stereo sample format");
                }
            }
            gains[owner.requested - 1] = 1;
        }

        @Override public AudioFormat getFormat() { return parts[0].getFormat(); }

        @Override
        public ByteBuffer read(int expectedSize) throws IOException {
            // Vanilla queues four blocks. Use 100 ms blocks to keep phase changes responsive.
            int frames = Math.max(1, expectedSize / getFormat().getFrameSize() / 10);
            ByteBuffer output = ByteBuffer.allocateDirect(frames * 4).order(ByteOrder.nativeOrder());
            int target = owner.requested - 1;
            float step = Math.min(0.2F, 1 - gains[target]);
            float remaining = 1 - gains[target];
            float[] delta = new float[3];
            if (remaining > 0) {
                for (int i = 0; i < 3; i++) delta[i] = (i == target ? step : -gains[i] * step / remaining);
            }
            for (int frame = 0; frame < frames; frame++) {
                float left = 0, right = 0;
                for (int i = 0; i < 3; i++) {
                    if (pcm[i] == null || pcm[i].remaining() < 4) {
                        try {
                            pcm[i] = parts[i].read(frames * 4);
                            if (pcm[i] == null || pcm[i].remaining() < 4)
                                throw new IOException("Empty audio in " + MOVEMENTS[i]);
                        } catch (IOException e) {
                            owner.failed = true;
                            throw e;
                        }
                    }
                    float gain = gains[i] + delta[i] * frame / frames;
                    left += pcm[i].getShort() * gain;
                    right += pcm[i].getShort() * gain;
                }
                output.putShort((short) Math.clamp((int) left, -32768, 32767));
                output.putShort((short) Math.clamp((int) right, -32768, 32767));
            }
            int dominant = 0;
            for (int i = 0; i < 3; i++) {
                gains[i] = Math.clamp(gains[i] + delta[i], 0F, 1F);
                if (gains[i] > gains[dominant]) dominant = i;
            }
            queued[cursor] = dominant + 1;
            cursor = (cursor + 1) % queued.length;
            owner.audible = queued[cursor];
            return output.flip();
        }

        static void closePart(AudioStream part) {
            try { part.close(); } catch (IOException ignored) {}
        }

        @Override
        public void close() {
            if (owner.started) {
                owner.started = false;
                CHANNELS.decrementAndGet();
            }
            for (var part : parts) closePart(part);
        }
    }
}
