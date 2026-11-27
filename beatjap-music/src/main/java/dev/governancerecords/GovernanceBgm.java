package dev.governancerecords;

import com.mojang.brigadier.arguments.StringArgumentType;
import java.util.HashMap;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.core.Holder;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.Music;
import net.minecraft.sounds.SoundEvent;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.client.event.RegisterClientCommandsEvent;
import net.neoforged.neoforge.client.event.SelectMusicEvent;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = GovernanceRecords.MOD_ID, value = Dist.CLIENT)
public final class GovernanceBgm {
    private static final String SOUND_NAMESPACE = "governance_bgm";
    private static final String TRACKS_PATH = "/" + GovernanceRecords.MOD_ID + "/bgm_tracks.txt";
    private static final Map<String, Track> TRACKS = loadTracks();
    private static final Component OFF_MESSAGE = Component.translatableWithFallback(
            "commands.governance_records.bgm.off", "Historical background music is off.");

    private static @Nullable Track selectedTrack;

    private GovernanceBgm() {}

    @SubscribeEvent
    public static void registerCommands(RegisterClientCommandsEvent event) {
        event.getDispatcher().register(Commands.literal("governancebgm")
                .executes(context -> showStatus(context.getSource()))
                .then(Commands.literal("off").executes(context -> {
                    clearSelection();
                    return showStatus(context.getSource());
                }))
                .then(Commands.argument("track", StringArgumentType.word())
                        .suggests((context, builder) -> {
                            for (Track track : TRACKS.values()) {
                                if (SharedSuggestionProvider.matchesSubStr(builder.getRemainingLowerCase(), track.id())) {
                                    builder.suggest(track.id(), track.title());
                                }
                            }
                            return builder.buildFuture();
                        })
                        .executes(context -> selectTrack(context.getSource(), StringArgumentType.getString(context, "track")))));
    }

    @SubscribeEvent(priority = EventPriority.LOWEST, receiveCanceled = true)
    public static void selectMusic(SelectMusicEvent event) {
        if (selectedTrack != null) {
            event.overrideMusic(selectedTrack.music());
        }
    }

    @SubscribeEvent
    public static void onDisconnect(ClientPlayerNetworkEvent.LoggingOut event) {
        clearSelection();
    }

    private static int selectTrack(CommandSourceStack source, String id) {
        Track track = TRACKS.get(id);
        if (track == null) {
            source.sendFailure(Component.translatableWithFallback(
                    "commands.governance_records.bgm.unknown_track", "Unknown background track %s.", id));
            return 0;
        }

        Minecraft minecraft = Minecraft.getInstance();
        if (minecraft.getSoundManager().getSoundEvent(track.music().sound().value().location()) == null) {
            source.sendFailure(Component.translatableWithFallback(
                    "commands.governance_records.bgm.unavailable", "Background track unavailable: %s.", track.title()));
            return 0;
        }

        if (selectedTrack != track) {
            minecraft.getMusicManager().stopPlaying();
            selectedTrack = track;
        }
        return showStatus(source);
    }

    private static void clearSelection() {
        Track previous = selectedTrack;
        selectedTrack = null;
        if (previous != null) {
            Minecraft.getInstance().getMusicManager().stopPlaying(previous.music());
        }
    }

    private static int showStatus(CommandSourceStack source) {
        Track track = selectedTrack;
        Component status = track == null ? OFF_MESSAGE : Component.translatableWithFallback(
                "commands.governance_records.bgm.playing", "Selected background track: %s.", track.title());
        source.sendSuccess(() -> status, false);
        return 1;
    }

    private static Map<String, Track> loadTracks() {
        Map<String, Track> tracks = new HashMap<>();
        for (String id : GovernanceRecords.readTrackIds(TRACKS_PATH)) {
            if (id.equals("off") || !id.matches("[a-z0-9_]+")) {
                throw new IllegalStateException("Invalid background track in " + TRACKS_PATH + ": " + id);
            }
            Identifier soundId = Identifier.fromNamespaceAndPath(SOUND_NAMESPACE, "bgm." + id);
            Music music = new Music(Holder.direct(SoundEvent.createVariableRangeEvent(soundId)), 0, 0, true);
            tracks.put(id, new Track(id, music));
        }
        return Map.copyOf(tracks);
    }

    private record Track(String id, Music music) {
        private Component title() {
            return Component.translatableWithFallback(SOUND_NAMESPACE + ".bgm." + id, id);
        }
    }
}
