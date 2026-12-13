package dev.beatjapworld;

import dev.beatjapworld.industry.ArsenalStructures;
import net.minecraft.core.registries.Registries;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.registries.DeferredRegister;

@Mod(BeatjapWorld.MOD_ID)
public final class BeatjapWorld {
    public static final String MOD_ID = "beatjap_world";

    public BeatjapWorld(IEventBus bus) {
        var processors = DeferredRegister.create(Registries.STRUCTURE_PROCESSOR, MOD_ID);
        processors.register("county_bank", () -> CountyBankProcessor.CODEC);
        processors.register(bus);
        var placements = DeferredRegister.create(Registries.STRUCTURE_PLACEMENT, MOD_ID);
        placements.register("dual_exclusion", () -> DualExclusionPlacement.CODEC);
        placements.register(bus);
        ArsenalStructures.register(bus);
    }
}
