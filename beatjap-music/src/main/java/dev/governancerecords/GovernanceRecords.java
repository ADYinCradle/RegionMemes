package dev.governancerecords;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.JukeboxSong;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

@Mod(GovernanceRecords.MOD_ID)
public final class GovernanceRecords {
    public static final String MOD_ID = "governance_records";
    private static final String TRACKS_PATH = "/" + MOD_ID + "/tracks.txt";
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(MOD_ID);
    private static final DeferredRegister<SoundEvent> SOUNDS = DeferredRegister.create(Registries.SOUND_EVENT, MOD_ID);

    private final List<DeferredItem<Item>> records;

    public GovernanceRecords(IEventBus modBus) {
        records = readTrackIds(TRACKS_PATH).stream().map(GovernanceRecords::registerRecord).toList();
        ITEMS.register(modBus);
        SOUNDS.register(modBus);
        modBus.addListener(this::addToCreativeTab);
    }

    private static DeferredItem<Item> registerRecord(String trackId) {
        Identifier id = Identifier.fromNamespaceAndPath(MOD_ID, trackId);
        ResourceKey<JukeboxSong> song = ResourceKey.create(Registries.JUKEBOX_SONG, id);
        SOUNDS.register(trackId, () -> SoundEvent.createVariableRangeEvent(id));
        return ITEMS.registerSimpleItem(trackId, properties -> properties.stacksTo(1).jukeboxPlayable(song));
    }

    private void addToCreativeTab(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey().equals(CreativeModeTabs.TOOLS_AND_UTILITIES)) {
            records.forEach(event::accept);
        }
    }

    static Set<String> readTrackIds(String path) {
        InputStream manifest = GovernanceRecords.class.getResourceAsStream(path);
        if (manifest == null) {
            throw new IllegalStateException("Missing track list " + path);
        }

        Set<String> trackIds = new LinkedHashSet<>();
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(manifest, StandardCharsets.UTF_8))) {
            String trackId;
            while ((trackId = reader.readLine()) != null) {
                if (trackId.isBlank()) {
                    continue;
                }
                if (!trackIds.add(trackId)) {
                    throw new IllegalStateException("Duplicate track in " + path + ": " + trackId);
                }
            }
        } catch (IOException exception) {
            throw new UncheckedIOException("Could not read " + path, exception);
        }

        if (trackIds.isEmpty()) {
            throw new IllegalStateException("Empty track list " + path);
        }
        return trackIds;
    }
}
