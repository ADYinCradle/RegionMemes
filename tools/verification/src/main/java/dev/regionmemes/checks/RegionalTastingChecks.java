package dev.regionmemes.checks;

import com.mojang.authlib.GameProfile;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.common.util.FakePlayer;

final class RegionalTastingChecks {
    private record Dish(String name, Holder<Attribute> attribute, double amount, Holder<MobEffect> effect) {}
    private static final List<Dish> DISHES = List.of(
            new Dish("san_zhi", Attributes.MAX_HEALTH, 2, MobEffects.REGENERATION),
            new Dish("cured_meat", Attributes.ARMOR, 1, MobEffects.RESISTANCE),
            new Dish("stinky_fish", Attributes.SUBMERGED_MINING_SPEED, 0.1, MobEffects.WATER_BREATHING),
            new Dish("fried_cicada", Attributes.JUMP_STRENGTH, 0.02, MobEffects.SPEED),
            new Dish("soybean_paste", Attributes.KNOCKBACK_RESISTANCE, 0.05, MobEffects.HASTE),
            new Dish("douzhi", Attributes.MAX_HEALTH, 2, MobEffects.REGENERATION),
            new Dish("stinky_amaranth", Attributes.ARMOR, 1, MobEffects.RESISTANCE),
            new Dish("niubie_hotpot", Attributes.ATTACK_DAMAGE, 1, MobEffects.STRENGTH),
            new Dish("tusundong", Attributes.OXYGEN_BONUS, 1, MobEffects.WATER_BREATHING),
            new Dish("luosifen", Attributes.MOVEMENT_SPEED, 0.005, MobEffects.SPEED),
            new Dish("fried_bamboo_worms", Attributes.MINING_EFFICIENCY, 1, MobEffects.HASTE),
            new Dish("stinky_tofu", Attributes.ARMOR_TOUGHNESS, 1, MobEffects.FIRE_RESISTANCE),
            new Dish("preserved_egg", Attributes.LUCK, 1, MobEffects.NIGHT_VISION),
            new Dish("zheergen", Attributes.ATTACK_SPEED, 0.2, MobEffects.JUMP_BOOST),
            new Dish("salty_soy_milk", Attributes.KNOCKBACK_RESISTANCE, 0.05, MobEffects.ABSORPTION));

    private record Bonus(Holder<Attribute> attribute, double amount) {}

    static void run(GameTestHelper test) {
        var level = test.getLevel();
        var player = new FakePlayer(level, new GameProfile(UUID.randomUUID(), "taste-check"));
        Map<Identifier, Bonus> expected = new HashMap<>();
        for (var dish : DISHES) {
            var name = dish.name();
            var id = Identifier.fromNamespaceAndPath("regional_memes", name);
            var stack = new ItemStack(BuiltInRegistries.ITEM.getOptional(id).orElseThrow());
            test.assertTrue(stack.has(DataComponents.FOOD) && stack.has(DataComponents.CONSUMABLE), "Inedible " + id);
            test.assertTrue(stack.get(DataComponents.FOOD).canAlwaysEat(), "Cannot taste at full hunger: " + id);
            test.assertTrue(stack.has(DataComponents.LORE) && stack.get(DataComponents.LORE).lines().size() >= 2,
                    "Missing first taste and timed bonus information for " + id);

            stack.copy().finishUsingItem(level, player);
            var key = Identifier.fromNamespaceAndPath("regional_memes", "dish/regional_memes/" + name);
            var first = bonuses(test, player);
            expected.put(key, new Bonus(dish.attribute(), dish.amount()));
            test.assertTrue(first.equals(expected), "Wrong permanent bonuses after " + id + ": " + first);

            test.assertTrue(player.getActiveEffects().size() == 1, "Expected one timed effect for " + id);
            var effect = player.getActiveEffects().iterator().next();
            test.assertTrue(effect.getEffect().equals(dish.effect()) && effect.getDuration() > 0,
                    "Wrong timed effect for " + id);
            player.removeEffect(effect.getEffect());

            // A second helping must reapply the timed effect without changing any saved bonus.
            stack.copy().finishUsingItem(level, player);
            test.assertTrue(bonuses(test, player).equals(expected), "Stacked or replaced permanent bonus for " + id);
            var refreshed = player.getEffect(effect.getEffect());
            test.assertTrue(player.getActiveEffects().size() == 1 && refreshed != null
                    && refreshed.getDuration() == effect.getDuration() && refreshed.getAmplifier() == effect.getAmplifier(),
                    "Second helping did not refresh the same effect for " + id);
            player.removeEffect(effect.getEffect());
        }
        test.succeed();
    }

    private static Map<Identifier, Bonus> bonuses(GameTestHelper test, FakePlayer player) {
        Map<Identifier, Bonus> result = new HashMap<>();
        // Attribute packing excludes transient modifiers from the active potion effect.
        for (var attribute : player.getAttributes().pack()) {
            for (var modifier : attribute.modifiers()) {
                var key = modifier.id();
                if (!key.getNamespace().equals("regional_memes") || !key.getPath().startsWith("dish/")) continue;
                var previous = result.put(key, new Bonus(attribute.attribute(), modifier.amount()));
                test.assertTrue(previous == null, "One dish modified multiple attributes: " + key);
            }
        }
        return result;
    }
}
