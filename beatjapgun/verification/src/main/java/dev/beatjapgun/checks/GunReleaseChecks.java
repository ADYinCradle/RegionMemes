package dev.beatjapgun.checks;

import net.minecraft.core.registries.Registries;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.registries.DeferredRegister;

@Mod("beatjapgun_checks")
public final class GunReleaseChecks {
    public GunReleaseChecks(IEventBus bus) {
        var tests = DeferredRegister.create(Registries.TEST_FUNCTION, "beatjapgun_checks");
        tests.register("armory_assembly", () -> ArmoryChecks::assembly);
        tests.register("armory_fittings", () -> ArmoryChecks::fittings);
        tests.register("armory_cycle", () -> ArmoryChecks::cycle);
        tests.register("scoped_fittings", () -> ArmoryChecks::scopedFittings);
        tests.register("legacy_saves", () -> ArmoryChecks::legacySaves);
        tests.register("shot_damage", () -> ArmoryChecks::shotDamage);
        tests.register("industry_materials", () -> IndustryChecks::materials);
        tests.register("lathe_barrel", () -> LatheChecks::barrel);
        tests.register("lathe_blueprint", () -> LatheChecks::blueprint);
        tests.register("lathe_template", () -> LatheChecks::template);
        tests.register(bus);
    }
}
