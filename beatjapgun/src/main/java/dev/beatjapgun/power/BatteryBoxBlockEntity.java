package dev.beatjapgun.power;

import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponentGetter;
import net.minecraft.core.component.DataComponentMap;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;

public final class BatteryBoxBlockEntity extends PoweredMachineBlockEntity {
    public static final int CAPACITY = 200_000;

    BatteryBoxBlockEntity(BlockPos pos, BlockState state) {
        super(BatteryBoxBlock.ENTITY.get(), pos, state, EnergyRole.STORAGE, CAPACITY,
                PowerGrid.TRANSFER_LIMIT, PowerGrid.TRANSFER_LIMIT);
    }

    @Override protected void tickMachine(ServerLevel level, BlockState state) {}

    @Override protected boolean allowsEnergyOutput(ServerLevel level) { return !level.hasNeighborSignal(worldPosition); }

    int comparatorSignal() {
        int stored = energyStorage().getAmountAsInt();
        return stored == 0 ? 0 : 1 + 14 * stored / CAPACITY;
    }

    @Override protected void applyImplicitComponents(DataComponentGetter components) {
        super.applyImplicitComponents(components);
        setStoredEnergy(components.getOrDefault(BatteryBoxBlock.STORED_ENERGY.get(), 0));
    }

    @Override protected void collectImplicitComponents(DataComponentMap.Builder components) {
        super.collectImplicitComponents(components);
        int stored = energyStorage().getAmountAsInt();
        if (stored > 0) components.set(BatteryBoxBlock.STORED_ENERGY.get(), stored);
    }
}
