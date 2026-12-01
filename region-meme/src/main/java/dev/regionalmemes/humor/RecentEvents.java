package dev.regionalmemes.humor;

import com.mojang.serialization.Codec;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;

public final class RecentEvents extends SavedData {
    private static final SavedDataType<RecentEvents> TYPE = new SavedDataType<>(Humor.id("recent_events"),
            () -> new RecentEvents(Map.of()), Codec.unboundedMap(Identifier.CODEC, Codec.STRING)
                    .xmap(RecentEvents::new, events -> events.names));
    private final Map<Identifier, String> names;

    private RecentEvents(Map<Identifier, String> names) { this.names = new HashMap<>(names); }

    private static RecentEvents data(ServerLevel level) {
        return level.getServer().overworld().getDataStorage().computeIfAbsent(TYPE);
    }

    public static Optional<String> get(ServerLevel level, Identifier event) {
        return Optional.ofNullable(data(level).names.get(event));
    }

    public static void record(ServerLevel level, Identifier event, String name) {
        var data = data(level);
        if (name.isBlank()) data.names.remove(event);
        else data.names.put(event, name);
        data.setDirty();
    }
}
