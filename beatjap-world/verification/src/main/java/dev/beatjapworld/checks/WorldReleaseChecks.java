package dev.beatjapworld.checks;

import net.minecraft.core.registries.Registries;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.registries.DeferredRegister;

@Mod("beatjap_world_checks")
public final class WorldReleaseChecks {
    public WorldReleaseChecks(IEventBus bus) {
        var tests = DeferredRegister.create(Registries.TEST_FUNCTION, "beatjap_world_checks");
        tests.register("settlement_generation", () -> SettlementChecks::generate);
        tests.register(bus);

        String probe = System.getProperty("beatjap_world.dimensionProbe");
        if (probe != null) NeoForge.EVENT_BUS.addListener(new DimensionProbe(probe)::onServerStarted);
    }
}
