package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.FittingStats;
import dev.beatjapgun.industry.MaterialTier;
import dev.beatjapgun.melee.BayonetStrike;
import dev.beatjapgun.melee.MeleeItems;
import dev.beatjapgun.melee.OfficerSword;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.NbtOps;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.item.crafting.SmithingRecipeInput;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModList;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;

final class MeleeChecks {
    private static final InteractionHand HAND = InteractionHand.MAIN_HAND;

    static void melee(GameTestHelper test) {
        var level = test.getLevel();
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        player.setNoGravity(true);
        player.setPos(test.absoluteVec(new Vec3(.5, 3, .5)));
        var sword = MeleeItems.OFFICER_SWORD.toStack();
        sword.set(OfficerSword.TASSEL.get(), OfficerSword.Tassel.COMPANY);
        player.setItemInHand(HAND, sword);
        player.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(Items.SHIELD));
        for (int i = 0; i < 15; i++) player.tick();
        test.assertTrue(sword.use(level, player, HAND) == InteractionResult.PASS && OfficerSword.sheathed(sword),
                "Normal use leaves the shield available");
        player.setItemInHand(InteractionHand.OFF_HAND, ItemStack.EMPTY);
        var target = test.spawnWithNoFreeWill(EntityTypes.COW, new Vec3(.5, 3, 2.5));
        target.getAttribute(Attributes.MAX_HEALTH).setBaseValue(40);
        target.setHealth(40);
        player.attack(target);
        test.assertTrue(target.getHealth() == 22 && !OfficerSword.sheathed(sword), "First swing draws and hits for 18");

        var enchantments = level.registryAccess().lookupOrThrow(Registries.ENCHANTMENT);
        var sharp = enchantments.getOrThrow(Enchantments.SHARPNESS);
        var sweep = enchantments.getOrThrow(Enchantments.SWEEPING_EDGE);
        var shortSword = item("huangpu_sword");
        test.assertTrue(sharp.value().canEnchant(shortSword) && !sweep.value().canEnchant(shortSword)
                && sweep.value().canEnchant(sword), "Only sweep weapons accept Sweeping Edge");
        sword.set(DataComponents.CUSTOM_NAME, Component.literal("Keepsake"));
        sword.enchant(sharp, 5);
        player.setXRot(-90);
        player.setShiftKeyDown(true);
        sword.use(level, player, HAND);
        player.setShiftKeyDown(false);
        var upgraded = sword;
        for (var addition : List.of(Items.DIAMOND, Items.NETHERITE_INGOT, Items.NETHER_STAR)) {
            var template = addition == Items.NETHERITE_INGOT ? Items.NETHERITE_UPGRADE_SMITHING_TEMPLATE : Armory.ORDNANCE_UPGRADE_TEMPLATE.get();
            var input = new SmithingRecipeInput(new ItemStack(template), upgraded, new ItemStack(addition));
            upgraded = level.recipeAccess().getRecipeFor(RecipeType.SMITHING, input, level).orElseThrow().value().assemble(input);
        }
        var ops = level.registryAccess().createSerializationContext(NbtOps.INSTANCE);
        upgraded = ItemStack.CODEC.parse(ops, ItemStack.CODEC.encodeStart(ops, upgraded).getOrThrow()).getOrThrow();
        test.assertTrue(OfficerSword.sheathed(upgraded) && upgraded.is(sword.getItem()) && upgraded.getDamageValue() == sword.getDamageValue()
                && upgraded.get(OfficerSword.TASSEL.get()) == OfficerSword.Tassel.COMPANY && MaterialTier.of(upgraded) == MaterialTier.STAR
                && upgraded.getHoverName().equals(sword.getHoverName()) && upgraded.getEnchantments().equals(sword.getEnchantments()),
                "Sheathing, smithing and reloading preserve the captured sword and its tassel");
        player.setItemInHand(HAND, upgraded);
        player.tick();
        float damage = (float) player.getAttributeValue(Attributes.ATTACK_DAMAGE);
        test.assertTrue(EnchantmentHelper.modifyDamage(level, upgraded, target, level.damageSources().playerAttack(player), damage) == 24,
                "Star plus Sharpness V gives 24 including player damage");
        target.discard();

        player.setItemInHand(HAND, shortSword);
        player.tick();
        test.assertTrue(Math.abs(player.getAttributeValue(Attributes.ATTACK_SPEED) - 1.8) < 1e-6
                && player.entityInteractionRange() == 2.5, "Survival short sword speed and reach");
        var spear = item("red_tassel_spear");
        player.setItemInHand(HAND, spear);
        player.tick();
        var range = player.getAttackRangeWith(spear);
        test.assertTrue(player.getAttributeValue(Attributes.ATTACK_DAMAGE) == 17
                && range.effectiveMinRange(player) == 2 && range.effectiveMaxRange(player) == 4.5, "Iron spear thrust and dead zone");

        var dirt = new BlockPos(0, 2, 0);
        test.setBlock(dirt, Blocks.DIRT);
        player.setItemInHand(HAND, item("sapper_shovel"));
        test.useBlock(dirt, player);
        test.assertBlockPresent(Blocks.DIRT_PATH, dirt);
        shield(test, player);
        if (ModList.get().isLoaded("beatjap")) drops(test);
        test.succeed();
    }

    private static ItemStack item(String id) {
        return new ItemStack(BuiltInRegistries.ITEM.getValue(Armory.id(id)));
    }

    private static void shield(GameTestHelper test, Player attacker) {
        var blocker = test.makeMockPlayer(GameType.SURVIVAL);
        blocker.setNoGravity(true);
        blocker.setPos(attacker.position().add(0, 0, -2));
        var shield = new ItemStack(Items.SHIELD);
        blocker.setItemInHand(HAND, shield);
        blocker.startUsingItem(HAND);
        for (int i = 0; i < 6; i++) blocker.tick();
        blocker.setYHeadRot(0);
        var star = FittingStats.of(MaterialTier.STAR).bayonet();
        attacker.setSprinting(true);
        BayonetStrike.hit(test.getLevel(), attacker, blocker, star, true);
        test.assertTrue(blocker.isBlocking() && blocker.getHealth() == 20, "Deployed bipod prevents a shield break");
        BayonetStrike.hit(test.getLevel(), attacker, blocker, star, false);
        test.assertTrue(blocker.getCooldowns().isOnCooldown(shield), "A sprinting star strike disables a blocking shield");
    }

    private static void drops(GameTestHelper test) {
        for (var unit : List.of("ri_private", "ri_company", "ri_division")) {
            var mob = ArmorPlateChecks.soldier(test, unit);
            mob.getRandom().setSeed(4109);
            var drops = new ArrayList<ItemEntity>();
            NeoForge.EVENT_BUS.post(new LivingDropsEvent(mob, test.getLevel().damageSources().generic(), drops, true));
            var tassels = drops.stream().map(ItemEntity::getItem).filter(stack -> stack.is(MeleeItems.OFFICER_SWORD.get()))
                    .map(stack -> stack.get(OfficerSword.TASSEL.get())).toList();
            var expected = switch (unit) {
                case "ri_company" -> List.of(OfficerSword.Tassel.COMPANY);
                case "ri_division" -> List.of(OfficerSword.Tassel.GENERAL);
                default -> List.of();
            };
            test.assertTrue(tassels.equals(expected), "Officer-only capture for " + unit + ": " + tassels);
            mob.discard();
        }
    }
}
