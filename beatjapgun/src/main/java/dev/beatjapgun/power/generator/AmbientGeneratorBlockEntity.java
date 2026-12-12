package dev.beatjapgun.power.generator;

import dev.beatjapgun.power.PoweredMachineBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.SectionPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.Fluids;
import net.minecraft.world.level.storage.ValueInput;

public final class AmbientGeneratorBlockEntity extends GeneratorBlockEntity {
    private static final int WHEEL_LIMIT = 4, WIND_SPACING = 5;
    private int rate, generated;
    private long nextSample;
    private double lastFrame;
    private float angle;

    AmbientGeneratorBlockEntity(BlockPos pos, BlockState state) {
        super(GeneratorBlock.AMBIENT_ENTITY.get(), pos, state);
    }

    static boolean canPlace(Level level, BlockPos pos, GeneratorKind kind) {
        return kind == GeneratorKind.WIND ? spaced(level, pos) : wheelSlot(level, pos, true);
    }

    // Commands can bypass placement. Give the first four cores in block order priority.
    private static boolean wheelSlot(Level level, BlockPos pos, boolean placing) {
        int count = 0;
        var chunk = loadedChunk(level, pos);
        if (chunk == null) return false;
        for (var other : chunk.getBlockEntitiesPos()) {
            if ((placing || other.compareTo(pos) < 0) && chunk.getBlockState(other).is(GeneratorBlock.WATER_WHEEL.get())
                    && ++count == WHEEL_LIMIT) return false;
        }
        return true;
    }

    private static boolean spaced(Level level, BlockPos pos) {
        int r = WIND_SPACING - 1;
        int minX = SectionPos.blockToSectionCoord(pos.getX() - r), maxX = SectionPos.blockToSectionCoord(pos.getX() + r);
        int minZ = SectionPos.blockToSectionCoord(pos.getZ() - r), maxZ = SectionPos.blockToSectionCoord(pos.getZ() + r);
        for (int x = minX; x <= maxX; x++) for (int z = minZ; z <= maxZ; z++) {
            var chunk = level.getChunkSource().getChunkNow(x, z);
            if (chunk == null) continue;
            for (var other : chunk.getBlockEntitiesPos()) {
                if (!other.equals(pos) && other.closerThan(pos, WIND_SPACING)
                        && chunk.getBlockState(other).is(GeneratorBlock.WIND.get())) return false;
            }
        }
        return true;
    }

    @Override protected void tickMachine(ServerLevel level, BlockState state) {
        if (level.getGameTime() >= nextSample) {
            nextSample = level.getGameTime() + 20;
            int sampled = kind == GeneratorKind.WATER_WHEEL ? waterPower(level, state.getValue(PoweredMachineBlock.FACING))
                    : windPower(level);
            if (sampled != rate) {
                rate = sampled;
                level.getChunkSource().blockChanged(worldPosition);
            }
        }
        generated = rate > 0 && allowsEnergyOutput(level) ? generateEnergy(rate) : 0;
        boolean active = generated > 0;
        if (active != state.getValue(PoweredMachineBlock.ACTIVE)) {
            setActive(level, active);
            level.updateNeighbourForOutputSignal(worldPosition, state.getBlock());
        }
    }

    private int waterPower(ServerLevel level, Direction facing) {
        if (!wheelSlot(level, worldPosition, false)) return 0;
        var center = worldPosition.relative(facing);
        int flow = 0;
        for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) {
            var pos = center.relative(facing.getClockWise(), x).above(y);
            var chunk = loadedChunk(level, pos);
            if (chunk != null && chunk.getFluidState(pos).is(Fluids.FLOWING_WATER)) flow++;
        }
        return flow == 0 ? 0 : 15 + Math.round(15 * (flow - 1) / 8F);
    }

    private int windPower(ServerLevel level) {
        if (!spaced(level, worldPosition)) return 0;
        int open = 0;
        for (int x = -1; x <= 1; x++) for (int z = -1; z <= 1; z++) {
            if ((x != 0 || z != 0) && clearRay(level, x, z)) open++;
        }
        if (open == 0) return 0;
        float height = Math.clamp(worldPosition.getY() / 80F, 0F, 1F);
        float power = 10 + 18 * height * open / 8;
        return Math.round(level.isRainingAt(worldPosition.above()) ? power * 1.25F : power);
    }

    private boolean clearRay(ServerLevel level, int x, int z) {
        for (int i = 1; i <= 3; i++) {
            var pos = worldPosition.offset(x * i, 0, z * i);
            var chunk = loadedChunk(level, pos);
            if (chunk == null || !chunk.getBlockState(pos).isAir()) return false;
        }
        return true;
    }

    public int rate() { return rate; }
    int generated() { return getBlockState().getValue(PoweredMachineBlock.ACTIVE) ? generated : 0; }

    @Override int comparatorSignal() {
        return getBlockState().getValue(PoweredMachineBlock.ACTIVE) ? Math.ceilDiv(15 * rate, kind.output) : 0;
    }

    @Override public ClientboundBlockEntityDataPacket getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }

    @Override public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        var tag = new CompoundTag();
        tag.putInt("rate", rate);
        return tag;
    }

    @Override protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        rate = input.getIntOr("rate", 0);
    }

    // Accumulate client time so a stopped rotor holds its position.
    public float rotorAngle(float partialTick) {
        double now = level.getGameTime() + (double) partialTick;
        if (getBlockState().getValue(PoweredMachineBlock.ACTIVE)) {
            float speed = kind == GeneratorKind.WIND ? .18F : .1F;
            angle = (float) ((angle + (now - lastFrame) * rate * speed) % 360);
        }
        lastFrame = now;
        return angle;
    }
}
