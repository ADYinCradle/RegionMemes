package dev.regionalmemes.dumpling;

import com.mojang.serialization.MapCodec;
import dev.regionalmemes.RegionalMemes;
import java.util.List;
import net.minecraft.core.NonNullList;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.CustomRecipe;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.level.Level;

public final class TableDumplingRecipe extends CustomRecipe {
    private static final int NO_FILLING = -1;
    private static final TableDumplingRecipe INSTANCE = new TableDumplingRecipe();

    public static final RecipeSerializer<TableDumplingRecipe> SERIALIZER = new RecipeSerializer<>(
            MapCodec.unit(INSTANCE), StreamCodec.unit(INSTANCE));

    private TableDumplingRecipe() {
    }

    @Override
    public boolean matches(CraftingInput input, Level level) {
        return findFillingSlot(input) != NO_FILLING;
    }

    @Override
    public ItemStack assemble(CraftingInput input) {
        int fillingSlot = findFillingSlot(input);
        if (fillingSlot == NO_FILLING) {
            return ItemStack.EMPTY;
        }

        ItemStack filling = input.getItem(fillingSlot).copyWithCount(1);
        ItemStack result = new ItemStack(BuiltInRegistries.ITEM.getValue(Identifier.fromNamespaceAndPath(RegionalMemes.MOD_ID, "raw_dumpling")));
        result.set(DataComponents.CONTAINER, ItemContainerContents.fromItems(List.of(filling)));
        return result;
    }

    @Override
    public NonNullList<ItemStack> getRemainingItems(CraftingInput input) {
        NonNullList<ItemStack> remaining = super.getRemainingItems(input);
        int fillingSlot = findFillingSlot(input);
        if (fillingSlot != NO_FILLING) {
            // The filling stays inside the dumpling and can return its container when eaten.
            remaining.set(fillingSlot, ItemStack.EMPTY);
        }
        return remaining;
    }

    @Override
    public RecipeSerializer<TableDumplingRecipe> getSerializer() {
        return RegionalMemes.TABLE_DUMPLING_RECIPE.get();
    }

    private static int findFillingSlot(CraftingInput input) {
        if (input.ingredientCount() != 2) return NO_FILLING;
        var wrapper = BuiltInRegistries.ITEM.getValue(Identifier.fromNamespaceAndPath(RegionalMemes.MOD_ID, "dumpling_wrapper"));
        boolean hasWrapper = false;
        int filling = NO_FILLING;
        for (int i = 0; i < input.size(); i++) {
            var item = input.getItem(i);
            if (item.is(wrapper)) hasWrapper = true;
            else if (item.has(DataComponents.FOOD)) filling = i;
        }
        return hasWrapper ? filling : NO_FILLING;
    }
}
