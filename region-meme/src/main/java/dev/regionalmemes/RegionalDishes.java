package dev.regionalmemes;

import dev.regionalmemes.cooking.DishBonus;
import java.util.List;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.food.FoodProperties;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.component.Consumables;
import net.minecraft.world.item.component.ItemLore;
import net.minecraft.world.item.consume_effects.ApplyStatusEffectsConsumeEffect;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

final class RegionalDishes {
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(RegionalMemes.MOD_ID);
    private static final List<DeferredItem<Item>> DISHES = List.of(
            dish("douzhi", 4, Attributes.MAX_HEALTH, 2, MobEffects.REGENERATION, 15),
            dish("stinky_amaranth", 4, Attributes.ARMOR, 1, MobEffects.RESISTANCE, 60),
            dish("niubie_hotpot", 9, Attributes.ATTACK_DAMAGE, 1, MobEffects.STRENGTH, 90),
            dish("tusundong", 5, Attributes.OXYGEN_BONUS, 1, MobEffects.WATER_BREATHING, 180),
            dish("luosifen", 8, Attributes.MOVEMENT_SPEED, 0.005, MobEffects.SPEED, 120),
            dish("fried_bamboo_worms", 5, Attributes.MINING_EFFICIENCY, 1, MobEffects.HASTE, 120),
            dish("stinky_tofu", 6, Attributes.ARMOR_TOUGHNESS, 1, MobEffects.FIRE_RESISTANCE, 90),
            dish("preserved_egg", 4, Attributes.LUCK, 1, MobEffects.NIGHT_VISION, 180),
            dish("zheergen", 4, Attributes.ATTACK_SPEED, 0.2, MobEffects.JUMP_BOOST, 90),
            dish("salty_soy_milk", 6, Attributes.KNOCKBACK_RESISTANCE, 0.05, MobEffects.ABSORPTION, 120));

    private RegionalDishes() {}

    private static DeferredItem<Item> dish(String id, int nutrition, Holder<Attribute> attribute,
            double bonus, Holder<MobEffect> effect, int seconds) {
        return ITEMS.registerSimpleItem(id, properties -> properties
                .food(new FoodProperties.Builder().nutrition(nutrition).saturationModifier(0.6F).alwaysEdible().build(),
                        Consumables.defaultFood()
                                .onConsume(new DishBonus(attribute, bonus))
                                .onConsume(new ApplyStatusEffectsConsumeEffect(new MobEffectInstance(effect, seconds * 20)))
                                .build())
                .component(DataComponents.LORE, new ItemLore(List.of(
                        Component.translatable("tooltip.regional_memes.first_helping",
                                Component.translatable(attribute.value().getDescriptionId()), format(bonus)),
                        Component.translatable("tooltip.regional_memes.each_helping",
                                effect.value().getDisplayName(), seconds)))));
    }

    private static String format(double value) {
        return java.math.BigDecimal.valueOf(value).stripTrailingZeros().toPlainString();
    }

    static void register(IEventBus bus) {
        ITEMS.register(bus);
        bus.addListener((BuildCreativeModeTabContentsEvent event) -> {
            if (event.getTabKey().equals(CreativeModeTabs.FOOD_AND_DRINKS)) {
                for (var item : DISHES) event.accept(item);
            }
        });
    }
}
