package dev.beatjap.soldier;

import com.mojang.serialization.MapCodec;
import dev.beatjap.Beatjap;
import java.util.List;
import java.util.Locale;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.WorldGenRegion;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.repository.Pack;
import net.minecraft.server.packs.repository.PackSource;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureProcessor;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate.StructureBlockInfo;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.ModList;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.common.ModConfigSpec;
import net.neoforged.neoforge.event.AddPackFindersEvent;
import net.neoforged.neoforge.event.EventHooks;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;
import org.jspecify.annotations.Nullable;

public final class RuralGarrison implements StructureProcessor {
    private static final MapCodec<RuralGarrison> CODEC = MapCodec.unit(new RuralGarrison());
    private static final AttachmentType<State> STATE = AttachmentType.builder(() -> State.NONE)
            .serialize(StringRepresentable.fromEnum(State::values).fieldOf("state")).build();
    private static final ModConfigSpec.Builder CONFIG = new ModConfigSpec.Builder();
    private static final ModConfigSpec.IntValue OCCUPIED = weight("occupied", 30);
    private static final ModConfigSpec.IntValue NATIONALIST = weight("nationalist", 20);
    private static final ModConfigSpec.IntValue GUERRILLA = weight("guerrilla", 35);
    private static final ModConfigSpec.IntValue NONE = weight("none", 15);
    private static final List<BlockPos> POSTS = List.of(new BlockPos(1, 1, 3), new BlockPos(3, 1, 2), new BlockPos(4, 1, 4));

    private enum State implements StringRepresentable {
        OCCUPIED(SoldierFaction.WEI, 3), NATIONALIST(SoldierFaction.GUO, 2), GUERRILLA(SoldierFaction.GONG, 3), NONE(null, 0);

        final @Nullable SoldierFaction faction;
        final int count;

        State(@Nullable SoldierFaction faction, int count) {
            this.faction = faction;
            this.count = count;
        }

        @Override public String getSerializedName() { return name().toLowerCase(Locale.ROOT); }
    }

    private static ModConfigSpec.IntValue weight(String key, int value) {
        return CONFIG.worldRestart().defineInRange(key, value, 0, Integer.MAX_VALUE / 4);
    }

    public static void register(IEventBus bus, ModContainer container) {
        var processors = DeferredRegister.create(Registries.STRUCTURE_PROCESSOR, Beatjap.MOD_ID);
        processors.register("rural_garrison", () -> CODEC);
        processors.register(bus);
        var attachments = DeferredRegister.create(NeoForgeRegistries.Keys.ATTACHMENT_TYPES, Beatjap.MOD_ID);
        attachments.register("rural_garrison", () -> STATE);
        attachments.register(bus);
        if (ModList.get().isLoaded("beatjap_world")) {
            container.registerConfig(ModConfig.Type.SYNCED, CONFIG.build(), "beatjap-garrison-server.toml");
            bus.addListener((AddPackFindersEvent event) -> event.addPackFinders(
                    Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "datapacks/rural_garrison"), PackType.SERVER_DATA,
                    Component.literal("Beatjap Rural Garrisons"), PackSource.BUILT_IN, true, Pack.Position.TOP));
        }
    }

    private static State choose(RandomSource random) {
        int occupied = OCCUPIED.get();
        int nationalist = occupied + NATIONALIST.get();
        int guerrilla = nationalist + GUERRILLA.get();
        int total = guerrilla + NONE.get();
        if (total == 0) return State.NONE;
        int roll = random.nextInt(total);
        if (roll < occupied) return State.OCCUPIED;
        if (roll < nationalist) return State.NATIONALIST;
        return roll < guerrilla ? State.GUERRILLA : State.NONE;
    }

    @Override public MapCodec<RuralGarrison> codec() { return CODEC; }

    @Override
    public StructureBlockInfo processBlock(LevelReader level, BlockPos origin, BlockPos reference, BlockPos local,
            StructureBlockInfo block, StructurePlaceSettings settings) {
        if (block.state().is(Blocks.BELL) && level instanceof WorldGenRegion region
                && region.getCenter().equals(ChunkPos.containing(block.pos()))) {
            place(region, origin, block.pos(), settings);
        }
        return block;
    }

    private static void place(WorldGenRegion region, BlockPos origin, BlockPos bell, StructurePlaceSettings settings) {
        var chunk = region.getChunk(bell);
        if (chunk.hasData(STATE)) return;
        var random = RandomSource.create(region.getSeed() ^ Mth.getSeed(bell));
        var state = choose(random);
        chunk.setData(STATE, state);
        if (state.faction == null) return;
        var unit = SoldierUnit.find(region.registryAccess(), state.faction, SoldierTier.PRIVATE).orElse(null);
        if (unit == null) return;
        // Both plazas start on a chunk corner. These interior tiles rotate with the bell into the same chunk.
        var home = origin.offset(StructureTemplate.calculateRelativePosition(settings, new BlockPos(2, 1, 3)));
        for (int i = 0; i < state.count; i++) {
            var pos = origin.offset(StructureTemplate.calculateRelativePosition(settings, POSTS.get(i)));
            var soldier = state.faction.soldierType().create(region.getLevel(), EntitySpawnReason.STRUCTURE);
            if (soldier == null) return; // The puppet type is disabled in Peaceful.
            soldier.snapTo(pos, random.nextFloat() * 360, 0);
            soldier.setSpawnUnit(unit.key().identifier());
            soldier.stationAt(home);
            EventHooks.finalizeMobSpawn(soldier, region, region.getCurrentDifficultyAt(pos), EntitySpawnReason.STRUCTURE, null);
            region.addFreshEntity(soldier);
        }
    }
}
