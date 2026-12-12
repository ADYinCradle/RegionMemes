package dev.beatjapgun.melee;

import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.MaterialTier;
import dev.beatjapgun.industry.WorkshopPlating;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.crafting.PlacementInfo;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.SmithingRecipe;
import net.minecraft.world.item.crafting.SmithingRecipeInput;
import net.minecraft.world.item.enchantment.Enchantable;
import net.minecraft.world.level.Level;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

record MeleeUpgradeRecipe(Ingredient template, Ingredient base, Ingredient addition) implements SmithingRecipe {
    private static final MapCodec<MeleeUpgradeRecipe> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Ingredient.CODEC.fieldOf("template").forGetter(MeleeUpgradeRecipe::template),
            Ingredient.CODEC.fieldOf("base").forGetter(MeleeUpgradeRecipe::base),
            Ingredient.CODEC.fieldOf("addition").forGetter(MeleeUpgradeRecipe::addition)
    ).apply(instance, MeleeUpgradeRecipe::new));
    private static final DeferredRegister<RecipeSerializer<?>> SERIALIZERS =
            DeferredRegister.create(Registries.RECIPE_SERIALIZER, BeatjapGun.MOD_ID);
    private static final DeferredHolder<RecipeSerializer<?>, RecipeSerializer<MeleeUpgradeRecipe>> SERIALIZER =
            SERIALIZERS.register("melee_upgrade", () -> new RecipeSerializer<>(CODEC, ByteBufCodecs.fromCodecWithRegistries(CODEC.codec())));

    static void register(IEventBus bus) { SERIALIZERS.register(bus); }

    private static MaterialTier next(SmithingRecipeInput input) {
        return WorkshopPlating.nextTier(MaterialTier.of(input.base()), input.addition());
    }

    @Override
    public boolean matches(SmithingRecipeInput input, Level level) {
        return SmithingRecipe.super.matches(input, level) && next(input) != null;
    }

    @Override
    public ItemStack assemble(SmithingRecipeInput input) {
        var result = input.base().copyWithCount(1);
        var tier = next(input);
        result.set(Armory.MATERIAL_TIER.get(), tier);
        if (tier == MaterialTier.GOLD) result.set(DataComponents.ENCHANTABLE, new Enchantable(MeleeConfig.GOLD_ENCHANTABILITY.get()));
        return result;
    }

    @Override public Optional<Ingredient> templateIngredient() { return Optional.of(template); }
    @Override public Ingredient baseIngredient() { return base; }
    @Override public Optional<Ingredient> additionIngredient() { return Optional.of(addition); }
    @Override public RecipeSerializer<MeleeUpgradeRecipe> getSerializer() { return SERIALIZER.get(); }
    @Override public PlacementInfo placementInfo() { return PlacementInfo.create(List.of(template, base, addition)); }
    @Override public boolean isSpecial() { return true; }
    @Override public boolean showNotification() { return false; }
    @Override public String group() { return ""; }
}
