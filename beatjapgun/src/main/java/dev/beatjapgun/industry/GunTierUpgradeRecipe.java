package dev.beatjapgun.industry;

import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.GunLoadout;
import dev.beatjapgun.armory.HistoricGun;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.HolderGetter;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.resources.RegistryOps;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.crafting.PlacementInfo;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.SmithingRecipe;
import net.minecraft.world.item.crafting.SmithingRecipeInput;
import net.minecraft.world.level.Level;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public record GunTierUpgradeRecipe(Ingredient template, Ingredient base, Ingredient addition,
                                   List<MaterialTier> from, MaterialTier to,
                                   HolderGetter<DamageType> damageTypes) implements SmithingRecipe {
    private static final MapCodec<GunTierUpgradeRecipe> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Ingredient.CODEC.fieldOf("template").forGetter(GunTierUpgradeRecipe::template),
            Ingredient.CODEC.fieldOf("base").forGetter(GunTierUpgradeRecipe::base),
            Ingredient.CODEC.fieldOf("addition").forGetter(GunTierUpgradeRecipe::addition),
            MaterialTier.CODEC.listOf(1, MaterialTier.values().length).fieldOf("from").forGetter(GunTierUpgradeRecipe::from),
            MaterialTier.CODEC.fieldOf("to").forGetter(GunTierUpgradeRecipe::to),
            RegistryOps.retrieveGetter(Registries.DAMAGE_TYPE)
    ).apply(instance, GunTierUpgradeRecipe::new));

    private static final DeferredRegister<RecipeSerializer<?>> SERIALIZERS =
            DeferredRegister.create(Registries.RECIPE_SERIALIZER, BeatjapGun.MOD_ID);
    private static final DeferredHolder<RecipeSerializer<?>, RecipeSerializer<GunTierUpgradeRecipe>> SERIALIZER =
            SERIALIZERS.register("gun_tier_upgrade",
                    () -> new RecipeSerializer<>(CODEC, ByteBufCodecs.fromCodecWithRegistries(CODEC.codec())));

    public GunTierUpgradeRecipe { from = List.copyOf(from); }

    public static void register(IEventBus bus) { SERIALIZERS.register(bus); }

    @Override
    public boolean matches(SmithingRecipeInput input, Level level) {
        var gun = input.base();
        return gun.getItem() instanceof HistoricGun
                && SmithingRecipe.super.matches(input, level)
                && from.contains(MaterialTier.of(gun))
                && (to != MaterialTier.STAR || GunLoadout.of(gun).fittings().stream()
                        .noneMatch(fitting -> fitting.tier() == MaterialTier.STAR));
    }

    @Override
    public ItemStack assemble(SmithingRecipeInput input) {
        var upgraded = input.base().copyWithCount(1);
        GunTierEffects.apply(upgraded, to, damageTypes);
        return upgraded;
    }

    @Override public Optional<Ingredient> templateIngredient() { return Optional.of(template); }
    @Override public Ingredient baseIngredient() { return base; }
    @Override public Optional<Ingredient> additionIngredient() { return Optional.of(addition); }
    @Override public RecipeSerializer<GunTierUpgradeRecipe> getSerializer() { return SERIALIZER.get(); }
    @Override public PlacementInfo placementInfo() { return PlacementInfo.create(List.of(template, base, addition)); }
    @Override public boolean isSpecial() { return true; }
    @Override public boolean showNotification() { return false; }
    @Override public String group() { return ""; }
}
