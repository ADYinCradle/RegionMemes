package dev.beatjapgun.industry;

import com.google.common.collect.ImmutableSet;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.power.PoweredMachineBlock;
import dev.beatjapgun.power.processor.ProcessorBlock;
import it.unimi.dsi.fastutil.ints.Int2ObjectMaps;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.ai.village.poi.PoiType;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.npc.villager.VillagerProfession;
import net.minecraft.world.entity.schedule.Activity;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.EntityTickEvent;
import net.neoforged.neoforge.registries.DeferredRegister;
import org.jspecify.annotations.Nullable;

public final class ArsenalWorker {
    private static final String ID = "arsenal_worker";
    static final int WORK_INTERVAL = 40;
    public static final ResourceKey<PoiType> JOB_SITE = ResourceKey.create(Registries.POINT_OF_INTEREST_TYPE, Armory.id(ID));
    public static final ResourceKey<VillagerProfession> PROFESSION = ResourceKey.create(Registries.VILLAGER_PROFESSION, Armory.id(ID));
    private static final DeferredRegister<PoiType> POIS = DeferredRegister.create(Registries.POINT_OF_INTEREST_TYPE, BeatjapGun.MOD_ID);
    private static final DeferredRegister<VillagerProfession> PROFESSIONS = DeferredRegister.create(Registries.VILLAGER_PROFESSION, BeatjapGun.MOD_ID);

    private ArsenalWorker() {}

    public static void register(IEventBus bus) {
        POIS.register(ID, () -> new PoiType(ImmutableSet.<BlockState>builder()
                .addAll(SteelFurnaceBlock.BLOCK.get().getStateDefinition().getPossibleStates())
                .addAll(MachineLathe.BLOCK.get().getStateDefinition().getPossibleStates())
                .addAll(AmmoPressBlock.BLOCK.get().getStateDefinition().getPossibleStates())
                .addAll(ProcessorBlock.ARC_FURNACE.get().getStateDefinition().getPossibleStates())
                .addAll(ProcessorBlock.PLATE_PRESS.get().getStateDefinition().getPossibleStates())
                .addAll(ProcessorBlock.VEHICLE_PART_PRESS.get().getStateDefinition().getPossibleStates())
                .addAll(ProcessorBlock.OIL_REFINERY.get().getStateDefinition().getPossibleStates()).build(), 1, 1));
        PROFESSIONS.register(ID, () -> new VillagerProfession(
                Component.translatable("entity.beatjapgun.villager.arsenal_worker"),
                poi -> poi.is(JOB_SITE), poi -> poi.is(JOB_SITE), ImmutableSet.of(), ImmutableSet.of(),
                SoundEvents.VILLAGER_WORK_TOOLSMITH,
                Int2ObjectMaps.singleton(1, ResourceKey.create(Registries.TRADE_SET, Armory.id(ID)))));
        POIS.register(bus);
        PROFESSIONS.register(bus);
        NeoForge.EVENT_BUS.addListener(ArsenalWorker::tick);
    }

    private static void tick(EntityTickEvent.Post event) {
        if (!(event.getEntity() instanceof Villager villager) || villager.tickCount % WORK_INTERVAL != 0
                || !(villager.level() instanceof ServerLevel level)) return;
        var pos = activeSite(level, villager);
        if (pos != null) ArsenalWork.run(level, pos);
    }

    public static @Nullable BlockPos activeSite(ServerLevel level, Villager villager) {
        if (!villager.isAlive() || villager.isNoAi() || villager.isTrading()
                || !villager.getVillagerData().profession().is(PROFESSION)
                || !villager.getBrain().isActive(Activity.WORK)) return null;
        var site = villager.getBrain().getMemory(MemoryModuleType.JOB_SITE).orElse(null);
        if (site == null || !site.dimension().equals(level.dimension())) return null;
        var pos = site.pos();
        return pos.closerToCenterThan(villager.position(), 1.73) && level.isLoaded(pos)
                && level.getPoiManager().existsAtPosition(JOB_SITE, pos)
                && !level.getBlockState(pos).getValue(PoweredMachineBlock.DAMAGED) ? pos : null;
    }
}
