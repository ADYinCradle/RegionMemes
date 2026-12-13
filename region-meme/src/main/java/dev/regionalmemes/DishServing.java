package dev.regionalmemes;

import dev.regionalmemes.cooking.DishBonus;
import java.math.BigDecimal;
import java.util.List;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.food.FoodProperties;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.Consumables;
import net.minecraft.world.item.component.ItemLore;
import net.minecraft.world.item.consume_effects.ApplyStatusEffectsConsumeEffect;
import net.minecraft.world.item.consume_effects.ConsumeEffect;
import net.minecraft.world.level.Level;

/** Describes the effects once for the item tooltip and both ways of serving a dish. */
public record DishServing(Holder<Attribute> attribute, double amount, Holder<MobEffect> effect, int seconds) {
    static final DishServing SAN_ZHI = new DishServing(Attributes.MAX_HEALTH, 2, MobEffects.REGENERATION, 12);
    static final DishServing CURED_MEAT = new DishServing(Attributes.ARMOR, 1, MobEffects.RESISTANCE, 60);
    static final DishServing STINKY_FISH = new DishServing(Attributes.SUBMERGED_MINING_SPEED, 0.1, MobEffects.WATER_BREATHING, 120);
    static final DishServing FRIED_CICADA = new DishServing(Attributes.JUMP_STRENGTH, 0.02, MobEffects.SPEED, 90);
    static final DishServing SOYBEAN_PASTE = new DishServing(Attributes.KNOCKBACK_RESISTANCE, 0.05, MobEffects.HASTE, 60);
    public static final DishServing TABLE_DUMPLING = new DishServing(Attributes.LUCK, 1, MobEffects.ABSORPTION, 90);

    private List<ConsumeEffect> effects() {
        return List.of(new DishBonus(attribute, amount),
                new ApplyStatusEffectsConsumeEffect(new MobEffectInstance(effect, seconds * 20)));
    }

    private ItemLore lore() {
        return new ItemLore(List.of(
                Component.translatable("tooltip.regional_memes.first_helping",
                        Component.translatable(attribute.value().getDescriptionId()),
                        BigDecimal.valueOf(amount).stripTrailingZeros().toPlainString()),
                Component.translatable("tooltip.regional_memes.each_helping", effect.value().getDisplayName(), seconds)));
    }

    Item.Properties food(Item.Properties properties, int nutrition, float saturation, ConsumeEffect... extra) {
        var builder = Consumables.defaultFood();
        for (var action : effects()) builder.onConsume(action);
        for (var action : extra) builder.onConsume(action);
        return properties.food(new FoodProperties.Builder().nutrition(nutrition).saturationModifier(saturation)
                        .alwaysEdible().build(), builder.build())
                .component(DataComponents.LORE, lore());
    }

    // The dumpling must remain a placeable block, never a second edible filling.
    Item.Properties plate(Item.Properties properties) {
        return properties.component(DataComponents.LORE, lore().withLineAdded(
                Component.translatable("tooltip.regional_memes.table_dumpling.serve")));
    }

    public void serve(Level level, Player player, ItemStack dish) {
        for (var action : effects()) action.apply(level, dish, player);
    }
}
