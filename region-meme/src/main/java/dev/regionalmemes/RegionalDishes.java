package dev.regionalmemes;

import java.util.List;
import net.minecraft.core.Holder;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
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
        var serving = new DishServing(attribute, bonus, effect, seconds);
        return ITEMS.registerSimpleItem(id, properties -> serving.food(properties, nutrition, 0.6F));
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
