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
        tests.register("armory_handling", () -> ArmoryChecks::handling);
        tests.register("melee", () -> MeleeChecks::melee);
        tests.register("scoped_fittings", () -> ArmoryChecks::scopedFittings);
        tests.register("legacy_saves", () -> ArmoryChecks::legacySaves);
        tests.register("shot_damage", () -> ArmoryChecks::shotDamage);
        tests.register("gun_enchantments", () -> GunEnchantChecks::shots);
        tests.register("armor_plates", () -> ArmorPlateChecks::plates);
        tests.register("industry_materials", () -> IndustryChecks::materials);
        tests.register("machine_io_faces", () -> MachineIOChecks::faces);
        tests.register("machine_io_chain", () -> DirectTransferChecks::chain);
        tests.register("machine_io_backoff", () -> DirectTransferChecks::backoff);
        tests.register("conveyor_line", () -> ConveyorChecks::line);
        tests.register("belt_loader", () -> BeltLoaderChecks::transfer);
        tests.register("sorting_belt", () -> ConveyorChecks::sorting);
        tests.register("gun_tiers", () -> GunTierChecks::tiers);
        tests.register("redesign_registry", () -> IndustryChecks::redesignRegistry);
        tests.register("steel_furnace_smelts", () -> SteelFurnaceChecks::smelts);
        tests.register("steel_furnace_no_zinc", () -> SteelFurnaceChecks::noZinc);
        tests.register("ammo_press_redstone", () -> AmmoPressChecks::redstone);
        tests.register("ammo_press_iron_fallback", () -> AmmoPressChecks::ironFallback);
        tests.register("lathe_barrel", () -> LatheChecks::barrel);
        tests.register("lathe_blueprint", () -> LatheChecks::blueprint);
        tests.register("lathe_template", () -> LatheChecks::template);
        tests.register("lathe_power", () -> LatheChecks::power);
        tests.register("ammo_press_power", () -> AmmoPressChecks::power);
        tests.register("fitting_tiers", () -> IndustryChecks::fittingTiers);
        tests.register("crafting_recipe_collisions", () -> CraftingRecipeChecks::collisions);
        tests.register("gun_smithing", () -> SmithingChecks::upgrades);
        tests.register("compressed_gold", () -> CompressedGoldChecks::compression);
        tests.register("workshop_plating", () -> WorkshopPlatingChecks::plating);
        tests.register("arsenal_worker_furnace", () -> ArsenalWorkerChecks::furnace);
        tests.register("arsenal_worker_power", () -> ArsenalWorkerChecks::power);
        tests.register("quartermaster", () -> QuartermasterChecks::run);
        tests.register("arsenal_settlements", () -> ArsenalSettlementChecks::generate);
        tests.register("workshop_parts", () -> ArmoryChecks::assembleParts);
        tests.register("ammo_classes", () -> ArmoryChecks::ammoClasses);
        tests.register("capture_only", () -> CraftingRecipeChecks::captureOnly);
        tests.register("japanese_capture_loot", () -> JapaneseCaptureChecks::lootTables);
        tests.register("japanese_capture_repair", () -> JapaneseCaptureChecks::repair);
        tests.register("power_cable_transfer", () -> PowerGridChecks::cableTransfer);
        tests.register("power_aerial_wire", () -> PowerGridChecks::aerialWire);
        tests.register("ropeway_link", () -> RopewayChecks::link);
        tests.register("ropeway_cargo", () -> RopewayChecks::cargo);
        tests.register("power_battery_storage", () -> PowerGridChecks::batteryStorage);
        tests.register("generator_fuel", () -> GeneratorChecks::fuel);
        tests.register("generator_ambient", () -> GeneratorChecks::ambient);
        tests.register("processor_power", () -> ProcessorChecks::power);
        tests.register("processor_batches", () -> ProcessorChecks::batches);
        tests.register("emplacement_occupancy", () -> EmplacementChecks::occupancy);
        tests.register("emplacement_packing", () -> EmplacementChecks::packing);
        tests.register("emplacement_footprint", () -> EmplacementChecks::footprint);
        tests.register("emplacement_shells", () -> EmplacementChecks::shells);
        tests.register("emplacement_fire", () -> EmplacementChecks::fire);
        tests.register("emplacement_blast", () -> EmplacementChecks::blast);
        tests.register("emplacement_suppression", () -> SuppressionChecks::run);
        tests.register("mob_response", () -> SuppressionChecks::mobs);
        tests.register(bus);
    }
}
