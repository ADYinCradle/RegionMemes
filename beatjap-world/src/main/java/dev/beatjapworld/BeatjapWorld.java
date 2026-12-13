package dev.beatjapworld;

import dev.beatjapworld.end.WharfPiece;
import dev.beatjapworld.end.WharfStructure;
import dev.beatjapworld.industry.ArsenalStructures;
import net.minecraft.core.registries.Registries;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

@Mod(BeatjapWorld.MOD_ID)
public final class BeatjapWorld {
    public static final String MOD_ID = "beatjap_world";

    public BeatjapWorld(IEventBus bus) {
        var processors = DeferredRegister.create(Registries.STRUCTURE_PROCESSOR, MOD_ID);
        processors.register("county_bank", () -> CountyBankProcessor.CODEC);
        processors.register(bus);
        var structures = DeferredRegister.create(Registries.STRUCTURE_TYPE, MOD_ID);
        structures.register("county", () -> CountyStructure.TYPE);
        structures.register("island_wharf", () -> WharfStructure.TYPE);
        structures.register(bus);
        var pieces = DeferredRegister.create(Registries.STRUCTURE_PIECE, MOD_ID);
        pieces.register("county_exit", () -> CountyExit.TYPE);
        pieces.register("island_wharf", () -> WharfPiece.TYPE);
        pieces.register(bus);
        var attachments = DeferredRegister.create(NeoForgeRegistries.Keys.ATTACHMENT_TYPES, MOD_ID);
        attachments.register("county_exit", () -> CountyExit.PLAN);
        attachments.register("island_wharf", () -> WharfPiece.APPROVED);
        attachments.register(bus);
        var placements = DeferredRegister.create(Registries.STRUCTURE_PLACEMENT, MOD_ID);
        placements.register("dual_exclusion", () -> DualExclusionPlacement.CODEC);
        placements.register(bus);
        ArsenalStructures.register(bus);
    }
}
