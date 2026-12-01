package dev.beatjapgun.industry;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjapgun.armory.Armory;
import java.util.Optional;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ItemStackTemplate;
import net.minecraft.world.item.crafting.PlacementInfo;
import net.minecraft.world.item.crafting.Recipe;
import net.minecraft.world.item.crafting.RecipeBookCategories;
import net.minecraft.world.item.crafting.RecipeBookCategory;
import net.minecraft.world.item.crafting.RecipeInput;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.common.crafting.SizedIngredient;

public record LatheRecipe(SizedIngredient input, Optional<String> blueprint, Optional<SizedIngredient> copyBase,
                          ItemStackTemplate result) implements Recipe<LatheRecipe.Input> {
    static final MapCodec<LatheRecipe> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            SizedIngredient.NESTED_CODEC.fieldOf("input").forGetter(LatheRecipe::input),
            Codec.STRING.optionalFieldOf("blueprint").forGetter(LatheRecipe::blueprint),
            SizedIngredient.NESTED_CODEC.optionalFieldOf("copy_base").forGetter(LatheRecipe::copyBase),
            ItemStackTemplate.CODEC.fieldOf("result").forGetter(LatheRecipe::result)
    ).apply(instance, LatheRecipe::new));

    static final StreamCodec<RegistryFriendlyByteBuf, LatheRecipe> STREAM_CODEC = StreamCodec.composite(
            SizedIngredient.STREAM_CODEC, LatheRecipe::input,
            ByteBufCodecs.optional(ByteBufCodecs.STRING_UTF8), LatheRecipe::blueprint,
            ByteBufCodecs.optional(SizedIngredient.STREAM_CODEC), LatheRecipe::copyBase,
            ItemStackTemplate.STREAM_CODEC, LatheRecipe::result,
            LatheRecipe::new);

    static boolean isBlueprint(ItemStack stack) { return stack.is(Armory.GUN_BLUEPRINT.get()); }
    static boolean isOrdnanceTemplate(ItemStack stack) { return stack.is(Armory.ORDNANCE_UPGRADE_TEMPLATE.get()); }

    boolean acceptsBlueprint(ItemStack stack) {
        return isBlueprint(stack) && blueprint.filter(id -> id.equals(stack.get(Armory.BLUEPRINT_GUN.get()))).isPresent();
    }

    @Override
    public boolean matches(Input stacks, Level level) {
        return input.test(stacks.material())
                && (blueprint.isEmpty() || acceptsBlueprint(stacks.blueprint()))
                && (copyBase.isEmpty() || (isOrdnanceTemplate(stacks.template()) && copyBase.get().test(stacks.base())));
    }

    @Override public ItemStack assemble(Input stacks) { return result.create(); }
    @Override public boolean isSpecial() { return true; }
    @Override public boolean showNotification() { return false; }
    @Override public String group() { return ""; }
    @Override public RecipeType<LatheRecipe> getType() { return MachineLathe.RECIPE_TYPE.get(); }
    @Override public RecipeSerializer<LatheRecipe> getSerializer() { return MachineLathe.RECIPE_SERIALIZER.get(); }
    @Override public PlacementInfo placementInfo() { return PlacementInfo.NOT_PLACEABLE; }
    @Override public RecipeBookCategory recipeBookCategory() { return RecipeBookCategories.STONECUTTER; }

    public record Input(ItemStack material, ItemStack blueprint, ItemStack template, ItemStack base) implements RecipeInput {
        @Override public int size() { return 4; }
        @Override public ItemStack getItem(int slot) {
            return switch (slot) {
                case 0 -> material;
                case 1 -> blueprint;
                case 2 -> template;
                case 3 -> base;
                default -> throw new IndexOutOfBoundsException(slot);
            };
        }
    }
}
