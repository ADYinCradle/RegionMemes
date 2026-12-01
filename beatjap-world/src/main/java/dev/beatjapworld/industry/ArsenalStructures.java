package dev.beatjapworld.industry;

import dev.beatjapworld.BeatjapWorld;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.repository.Pack;
import net.minecraft.server.packs.repository.PackSource;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModList;
import net.neoforged.neoforge.event.AddPackFindersEvent;

public final class ArsenalStructures {
    private ArsenalStructures() {}

    public static void register(IEventBus bus) {
        bus.addListener(ArsenalStructures::addPack);
    }

    private static void addPack(AddPackFindersEvent event) {
        if (ModList.get().isLoaded("beatjapgun")) {
            event.addPackFinders(Identifier.fromNamespaceAndPath(BeatjapWorld.MOD_ID, "datapacks/arsenal"),
                    PackType.SERVER_DATA, Component.literal("Beatjap World Arsenals"),
                    PackSource.BUILT_IN, true, Pack.Position.TOP);
        }
    }
}
