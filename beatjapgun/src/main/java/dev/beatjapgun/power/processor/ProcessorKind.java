package dev.beatjapgun.power.processor;

import java.util.List;
import net.minecraft.core.Direction;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

public enum ProcessorKind {
    ARC_FURNACE("arc_furnace", 60, 100, new int[]{0, 1}, new Input(10, 53), new Input(31, 53)),
    PLATE_PRESS("plate_press", 60, 120, new int[]{0, 1, 2, 3},
            new Input(10, 45), new Input(31, 45), new Input(10, 66), new Input(31, 66)),
    VEHICLE_PART_PRESS("vehicle_part_press", 80, 160, new int[]{0, 1, 2},
            new Input(10, 45), new Input(31, 45), new Input(20, 66)),
    OIL_REFINERY("oil_refinery", 30, 160, new int[]{0, 1},
            new Input(10, 49), new Input(31, 49), new Input(10, 76));

    public static final int WATER = 2;
    private static final int[] BUCKET = {WATER}, NONE = {};
    public final String id;
    public final int fePerTick, ticks, capacity, output;
    record Input(int x, int y) {}
    final Input[] inputs;
    private final int[] top, bottom;

    ProcessorKind(String id, int fePerTick, int ticks, int[] top, Input... inputs) {
        this.id = id;
        this.fePerTick = fePerTick;
        this.ticks = ticks;
        capacity = 2 * ticks * fePerTick;
        this.inputs = inputs;
        output = inputs.length;
        this.top = top;
        bottom = new int[]{output};
    }

    List<ProcessorRecipe> recipes() {
        return switch (this) {
            case ARC_FURNACE -> ProcessorRecipe.SMELTING;
            case PLATE_PRESS -> ProcessorRecipe.PLATES;
            case VEHICLE_PART_PRESS -> ProcessorRecipe.PARTS;
            case OIL_REFINERY -> ProcessorRecipe.OILS;
        };
    }

    int[] slots(Direction side) {
        return switch (side) {
            case UP -> top;
            case DOWN -> bottom;
            default -> this == OIL_REFINERY ? BUCKET : NONE;
        };
    }

    boolean accepts(int slot, ItemStack stack) {
        if (slot == output) return false;
        if (this == OIL_REFINERY && slot == WATER) return stack.is(Items.WATER_BUCKET);
        for (var recipe : recipes()) if (recipe.accepts(stack)) return true;
        return false;
    }
}
