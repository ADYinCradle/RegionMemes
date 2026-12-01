package dev.beatjapworld;

import dev.beatjapworld.industry.ArsenalStructures;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;

@Mod(BeatjapWorld.MOD_ID)
public final class BeatjapWorld {
    public static final String MOD_ID = "beatjap_world";

    public BeatjapWorld(IEventBus bus) {
        ArsenalStructures.register(bus);
    }
}
