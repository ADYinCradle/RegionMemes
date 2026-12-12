package dev.beatjapgun.power;

import java.util.function.Supplier;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.transfer.TransferPreconditions;
import net.neoforged.neoforge.transfer.energy.EnergyHandler;
import net.neoforged.neoforge.transfer.transaction.SnapshotJournal;
import net.neoforged.neoforge.transfer.transaction.TransactionContext;

public abstract class PoweredMachineBlockEntity extends BlockEntity {
    public enum EnergyRole { SOURCE, CONSUMER, STORAGE }

    private final EnergyRole role;
    private final MachineEnergy energy;

    protected PoweredMachineBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state, EnergyRole role,
            int capacity, int maxInput, int maxOutput) {
        super(type, pos, state);
        this.role = role;
        energy = new MachineEnergy(capacity, maxInput, maxOutput);
    }

    public static <T extends PoweredMachineBlockEntity> void registerEnergy(
            IEventBus bus, Supplier<? extends BlockEntityType<T>> type) {
        bus.addListener((RegisterCapabilitiesEvent e) ->
                e.registerBlockEntity(Capabilities.Energy.BLOCK, type.get(), (machine, side) -> machine.energyStorage()));
    }

    public final EnergyHandler energyStorage() { return energy; }
    public final EnergyRole energyRole() { return role; }
    public final boolean isDamaged() { return getBlockState().getValue(PoweredMachineBlock.DAMAGED); }

    @Override public void onLoad() {
        super.onLoad();
        if (level instanceof ServerLevel server) PowerGrid.get(server).putNode(worldPosition, PowerGrid.NodeKind.MACHINE);
    }

    @Override public void preRemoveSideEffects(BlockPos pos, BlockState state) {
        if (level instanceof ServerLevel server) PowerGrid.get(server).removeNode(pos, PowerGrid.NodeKind.MACHINE);
        super.preRemoveSideEffects(pos, state);
    }

    final void serverTick(ServerLevel level, BlockState state) {
        if (state.getValue(PoweredMachineBlock.DAMAGED)) return;
        tickMachine(level, state);
    }

    protected abstract void tickMachine(ServerLevel level, BlockState state);

    protected final void setActive(ServerLevel level, boolean active) {
        var state = getBlockState();
        var updated = state.trySetValue(PoweredMachineBlock.ACTIVE, active && !isDamaged());
        if (state != updated) level.setBlock(worldPosition, updated, Block.UPDATE_CLIENTS);
    }

    protected boolean allowsEnergyInput(ServerLevel level) { return true; }
    protected boolean allowsEnergyOutput(ServerLevel level) { return true; }

    /** Adds locally generated FE, returning the amount that fit in the buffer. */
    protected final int generateEnergy(int amount) {
        TransferPreconditions.checkNonNegative(amount);
        if (!canOperate()) return 0;
        int accepted = Math.min(amount, energy.capacity - energy.amount);
        setStoredEnergy(energy.amount + accepted);
        return accepted;
    }

    /** Spends an entire work cost, returning false when the buffer cannot cover it. */
    protected final boolean consumeEnergy(int amount) {
        TransferPreconditions.checkNonNegative(amount);
        if (!canOperate() || energy.amount < amount) return false;
        setStoredEnergy(energy.amount - amount);
        return true;
    }

    private boolean canOperate() {
        return level instanceof ServerLevel server && !isRemoved() && !isDamaged()
                && PowerGrid.isLoaded(server, worldPosition);
    }

    protected final void setStoredEnergy(int amount) {
        int bounded = Math.clamp(amount, 0, energy.capacity);
        if (bounded == energy.amount) return;
        energy.amount = bounded;
        setChanged();
    }

    @Override protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        energy.amount = Math.clamp(input.getIntOr("energy", 0), 0, energy.capacity);
    }

    @Override protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        output.putInt("energy", energy.amount);
    }

    private record EnergySnapshot(int amount, int inserted, int extracted) {}

    private final class MachineEnergy extends SnapshotJournal<EnergySnapshot> implements EnergyHandler {
        private final int capacity, maxInput, maxOutput;
        private int amount, inserted, extracted;
        private long budgetTick = Long.MIN_VALUE;

        private MachineEnergy(int capacity, int maxInput, int maxOutput) {
            TransferPreconditions.checkNonNegative(capacity);
            TransferPreconditions.checkNonNegative(maxInput);
            TransferPreconditions.checkNonNegative(maxOutput);
            this.capacity = capacity;
            this.maxInput = maxInput;
            this.maxOutput = maxOutput;
        }

        @Override public long getAmountAsLong() { return amount; }
        @Override public long getCapacityAsLong() { return capacity; }

        private void resetBudget(long tick) {
            if (budgetTick == tick) return;
            budgetTick = tick;
            inserted = extracted = 0;
        }

        @Override public int insert(int requested, TransactionContext transaction) {
            TransferPreconditions.checkNonNegative(requested);
            if (!canOperate() || !allowsEnergyInput((ServerLevel) level)) return 0;
            resetBudget(level.getGameTime());
            int accepted = Math.min(requested, Math.min(capacity - amount, maxInput - inserted));
            if (accepted > 0) {
                updateSnapshots(transaction);
                amount += accepted;
                inserted += accepted;
            }
            return accepted;
        }

        @Override public int extract(int requested, TransactionContext transaction) {
            TransferPreconditions.checkNonNegative(requested);
            if (!canOperate() || !allowsEnergyOutput((ServerLevel) level)) return 0;
            resetBudget(level.getGameTime());
            int sent = Math.min(requested, Math.min(amount, maxOutput - extracted));
            if (sent > 0) {
                updateSnapshots(transaction);
                amount -= sent;
                extracted += sent;
            }
            return sent;
        }

        @Override protected EnergySnapshot createSnapshot() { return new EnergySnapshot(amount, inserted, extracted); }

        @Override protected void revertToSnapshot(EnergySnapshot snapshot) {
            amount = snapshot.amount();
            inserted = snapshot.inserted();
            extracted = snapshot.extracted();
        }

        @Override protected void onRootCommit(EnergySnapshot original) {
            if (amount != original.amount() && !isRemoved()) setChanged();
        }
    }
}
