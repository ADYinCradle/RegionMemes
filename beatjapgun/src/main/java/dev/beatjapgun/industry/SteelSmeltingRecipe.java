package dev.beatjapgun.industry;

import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.util.ExtraCodecs;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ItemStackTemplate;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.crafting.PlacementInfo;
import net.minecraft.world.item.crafting.Recipe;
import net.minecraft.world.item.crafting.RecipeBookCategories;
import net.minecraft.world.item.crafting.RecipeBookCategory;
import net.minecraft.world.item.crafting.RecipeInput;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.Level;

public record SteelSmeltingRecipe(CountedIngredient first, CountedIngredient second, ItemStackTemplate result,
                                  int cookingTime) implements Recipe<SteelSmeltingRecipe.Input> {
    private static final MapCodec<SteelSmeltingRecipe> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            CountedIngredient.CODEC.fieldOf("first").forGetter(SteelSmeltingRecipe::first),
            CountedIngredient.CODEC.fieldOf("second").forGetter(SteelSmeltingRecipe::second),
            ItemStackTemplate.CODEC.fieldOf("result").forGetter(SteelSmeltingRecipe::result),
            ExtraCodecs.POSITIVE_INT.fieldOf("cookingtime").forGetter(SteelSmeltingRecipe::cookingTime)
    ).apply(i, SteelSmeltingRecipe::new));
    private static final StreamCodec<RegistryFriendlyByteBuf, SteelSmeltingRecipe> STREAM_CODEC = StreamCodec.composite(
            CountedIngredient.STREAM_CODEC, SteelSmeltingRecipe::first,
            CountedIngredient.STREAM_CODEC, SteelSmeltingRecipe::second,
            ItemStackTemplate.STREAM_CODEC, SteelSmeltingRecipe::result,
            ByteBufCodecs.VAR_INT, SteelSmeltingRecipe::cookingTime, SteelSmeltingRecipe::new);
    static final RecipeSerializer<SteelSmeltingRecipe> SERIALIZER = new RecipeSerializer<>(CODEC, STREAM_CODEC);

    @Override public boolean matches(Input input, Level level) {
        return matchesInOrder(input) || first.matches(input.right()) && second.matches(input.left());
    }

    boolean matchesInOrder(Input input) { return first.matches(input.left()) && second.matches(input.right()); }

    boolean accepts(ItemStack stack, ItemStack other) {
        return first.accepts(stack) && (other.isEmpty() || second.accepts(other))
                || second.accepts(stack) && (other.isEmpty() || first.accepts(other));
    }

    @Override public ItemStack assemble(Input input) { return result.create(); }
    @Override public boolean isSpecial() { return true; }
    @Override public boolean showNotification() { return false; }
    @Override public String group() { return ""; }
    @Override public RecipeType<SteelSmeltingRecipe> getType() { return SteelFurnaceBlock.RECIPE_TYPE.get(); }
    @Override public RecipeSerializer<SteelSmeltingRecipe> getSerializer() { return SteelFurnaceBlock.RECIPE_SERIALIZER.get(); }
    @Override public PlacementInfo placementInfo() { return PlacementInfo.NOT_PLACEABLE; }
    @Override public RecipeBookCategory recipeBookCategory() { return RecipeBookCategories.BLAST_FURNACE_MISC; }

    public record CountedIngredient(Ingredient ingredient, int count) {
        private static final MapCodec<CountedIngredient> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
                Ingredient.CODEC.fieldOf("ingredient").forGetter(CountedIngredient::ingredient),
                ExtraCodecs.POSITIVE_INT.fieldOf("count").forGetter(CountedIngredient::count)
        ).apply(i, CountedIngredient::new));
        private static final StreamCodec<RegistryFriendlyByteBuf, CountedIngredient> STREAM_CODEC = StreamCodec.composite(
                Ingredient.CONTENTS_STREAM_CODEC, CountedIngredient::ingredient,
                ByteBufCodecs.VAR_INT, CountedIngredient::count, CountedIngredient::new);

        boolean accepts(ItemStack stack) { return !stack.isEmpty() && ingredient.test(stack); }
        boolean matches(ItemStack stack) { return stack.getCount() >= count && accepts(stack); }
    }

    public record Input(ItemStack left, ItemStack right) implements RecipeInput {
        @Override public int size() { return 2; }

        @Override public ItemStack getItem(int slot) {
            return switch (slot) {
                case 0 -> left;
                case 1 -> right;
                default -> throw new IndexOutOfBoundsException(slot);
            };
        }
    }
}
