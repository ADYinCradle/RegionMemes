package dev.beatjapgun.power.io;

import dev.beatjapgun.power.PoweredMachineBlock;
import java.util.Arrays;
import java.util.EnumMap;
import java.util.function.Function;
import java.util.stream.Stream;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.storage.TagValueOutput;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import org.jspecify.annotations.Nullable;

/** Directions are world-space normals pointing out of the machine. */
public final class ItemFaces {
    private static final int[] NONE = {};
    private final BlockEntity owner;
    private final int[] input, output, fuel, both;
    private final Function<Direction, FaceMode> defaults;
    private final EnumMap<Direction, FaceMode> modes = new EnumMap<>(Direction.class);
    private @Nullable DirectTransfer transfer;

    public ItemFaces(BlockEntity owner, int[] input, int[] output, int... fuel) {
        this(owner, side -> FaceMode.BOTH, input, output, fuel);
    }

    public ItemFaces(BlockEntity owner, Function<Direction, FaceMode> defaults, int[] input, int[] output, int... fuel) {
        this.owner = owner;
        this.defaults = defaults;
        this.input = input;
        this.output = output;
        this.fuel = fuel;
        both = Stream.of(input, fuel, output).flatMapToInt(Arrays::stream).distinct().toArray();
        for (var side : Direction.values()) modes.put(side, defaultMode(side));
    }

    public FaceMode defaultMode(Direction side) { return defaults.apply(side); }
    public FaceMode mode(Direction side) { return modes.get(side); }
    public boolean hasFuel() { return fuel.length != 0; }

    void tick(ServerLevel level, MachineIO machine) {
        if (transfer == null) transfer = new DirectTransfer(level, owner.getBlockPos(), machine);
        transfer.tick(level.getGameTime());
    }

    public void cycle(Direction side, boolean reverse) {
        set(side, mode(side).next(reverse, hasFuel()));
    }

    public void set(Direction side, FaceMode mode) {
        if (!(owner.getLevel() instanceof ServerLevel server)) return;
        mode = supported(mode);
        if (modes.put(side, mode) == mode) return;
        owner.setChanged();
        server.getChunkSource().blockChanged(owner.getBlockPos());
    }

    private FaceMode supported(FaceMode mode) {
        return mode == FaceMode.FUEL && !hasFuel() ? FaceMode.BOTH : mode;
    }

    public FaceMode activeMode(Direction side) {
        return owner.getBlockState().getValue(PoweredMachineBlock.DAMAGED) ? FaceMode.OFF : mode(side);
    }

    int[] slots(FaceMode mode) {
        return switch (mode) {
            case BOTH -> both;
            case INPUT -> input;
            case OUTPUT -> output;
            case FUEL -> fuel;
            case OFF -> NONE;
        };
    }

    public void save(ValueOutput output) {
        var faces = output.child("item_faces");
        modes.forEach((side, mode) -> faces.putString(side.getSerializedName(), mode.getSerializedName()));
    }

    public void load(ValueInput input) {
        var faces = input.childOrEmpty("item_faces");
        for (var side : Direction.values()) {
            var mode = faces.read(side.getSerializedName(), FaceMode.CODEC).orElse(defaultMode(side));
            modes.put(side, supported(mode));
        }
    }

    public CompoundTag updateTag() {
        var output = TagValueOutput.createWithoutContext(ProblemReporter.DISCARDING);
        save(output);
        return output.buildResult();
    }
}
