package dev.beatjapgun.power;

import java.util.List;
import java.util.Optional;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.level.storage.TagValueOutput;

public final class CargoDisplay {
    private CargoDisplay() {}

    public static CompoundTag sampleTag(HolderLookup.Provider registries, ItemStack sample) {
        var output = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, registries);
        output.store("sample", ItemStack.OPTIONAL_CODEC, stack(sample));
        return output.buildResult();
    }

    // Never put arbitrary contents, text, or mod data from the inventory on the wire.
    public static ItemStack stack(ItemStack original) {
        if (original.isEmpty()) return ItemStack.EMPTY;
        var stack = new ItemStack(original.getItem(), original.getCount());
        stack.copyFrom(DataComponents.MAX_STACK_SIZE, original);
        stack.copyFrom(DataComponents.MAX_DAMAGE, original);
        stack.copyFrom(DataComponents.DAMAGE, original);
        stack.copyFrom(DataComponents.DYED_COLOR, original);
        stack.copyFrom(DataComponents.BASE_COLOR, original);
        var potion = original.get(DataComponents.POTION_CONTENTS);
        if (potion != null) stack.set(DataComponents.POTION_CONTENTS, new PotionContents(
                Optional.empty(), Optional.of(potion.getColor()), List.of(), Optional.empty()));
        var model = original.get(DataComponents.ITEM_MODEL);
        if (model != null && model.toString().length() <= 256) stack.set(DataComponents.ITEM_MODEL, model);
        var data = original.get(DataComponents.CUSTOM_MODEL_DATA);
        if (data != null && data.floats().size() <= 64 && data.flags().size() <= 64 && data.colors().size() <= 64
                && data.strings().size() <= 16 && data.strings().stream().allMatch(s -> s.length() <= 128))
            stack.set(DataComponents.CUSTOM_MODEL_DATA, data);
        if (original.hasFoil() != stack.hasFoil()) stack.set(DataComponents.ENCHANTMENT_GLINT_OVERRIDE, original.hasFoil());
        return stack;
    }
}
