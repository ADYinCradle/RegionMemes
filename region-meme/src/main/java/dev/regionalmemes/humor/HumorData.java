package dev.regionalmemes.humor;

import com.google.gson.JsonElement;
import com.mojang.logging.LogUtils;
import com.mojang.serialization.Codec;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Consumer;
import java.util.function.Function;
import net.minecraft.resources.FileToIdConverter;
import net.minecraft.resources.Identifier;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.SimpleJsonResourceReloadListener;
import net.minecraft.util.ExtraCodecs;
import net.minecraft.util.profiling.ProfilerFiller;
import net.neoforged.neoforge.event.AddServerReloadListenersEvent;

final class HumorData {
    static Map<Identifier, Meme> memes = Map.of();
    static Map<Identifier, List<Decoration>> decorations = Map.of();
    private static Map<Identifier, Region.Tier> tiers = Map.of();

    static void reload(AddServerReloadListenersEvent event) {
        listen(event, "meme", ExtraCodecs.JSON.xmap(JsonElement::getAsJsonObject, json -> json),
                Meme::read, entries -> memes = entries);
        listen(event, "decoration", ExtraCodecs.JSON.xmap(JsonElement::getAsJsonObject, json -> json),
                Decoration::readSteps, entries -> decorations = entries);
        listen(event, "village_tier", Region.Tier.CODEC.fieldOf("tier").codec(),
                Function.identity(), entries -> tiers = entries);
    }

    private static <T, R> void listen(AddServerReloadListenersEvent event, String path, Codec<T> codec,
            Function<T, R> decode, Consumer<Map<Identifier, R>> install) {
        event.addListener(Humor.id(path), new SimpleJsonResourceReloadListener<T>(codec,
                FileToIdConverter.json("regional_memes/" + path)) {
            @Override
            protected void apply(Map<Identifier, T> values, ResourceManager manager, ProfilerFiller profiler) {
                var result = new LinkedHashMap<Identifier, R>();
                values.keySet().stream().sorted().forEach(id -> {
                    try {
                        result.put(id, decode.apply(values.get(id)));
                    } catch (RuntimeException exception) {
                        LogUtils.getLogger().error("Invalid {} {}: {}", path, id, exception.toString());
                    }
                });
                install.accept(java.util.Collections.unmodifiableMap(result));
            }
        });
    }

    static Region.Tier tier(Identifier structure) { return tiers.getOrDefault(structure, Region.Tier.RURAL); }
}
