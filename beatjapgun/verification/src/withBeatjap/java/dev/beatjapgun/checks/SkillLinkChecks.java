package dev.beatjapgun.checks;

import dev.beatjap.skill.Skill;
import dev.beatjap.skill.SkillMenu;
import dev.beatjap.skill.SkillProgress;
import dev.beatjapgun.armor.ArmorPlates;
import dev.beatjapgun.armor.PlateTier;
import dev.beatjapgun.armory.*;
import dev.beatjapgun.compat.SkillLink;
import dev.beatjapgun.enchant.GunEnchantment;
import dev.beatjapgun.industry.GunTierEffects;
import dev.beatjapgun.industry.MaterialTier;
import dev.beatjapgun.melee.MeleeItems;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.NeoForgeRegistries;
import net.neoforged.neoforge.registries.RegisterEvent;

@EventBusSubscriber(modid = "beatjapgun_checks")
public final class SkillLinkChecks {
    private static final DeferredHolder<AttachmentType<?>, AttachmentType<SkillProgress>> PROGRESS =
            DeferredHolder.create(NeoForgeRegistries.Keys.ATTACHMENT_TYPES, Identifier.parse("beatjap:skills"));
    private static final InteractionHand HAND = InteractionHand.MAIN_HAND;
    private static final WeaponBody BODY = WeaponBody.ZHONGZHENG_RIFLE;

    @SubscribeEvent
    public static void register(RegisterEvent event) {
        event.register(Registries.TEST_FUNCTION, Identifier.parse("beatjapgun_checks:skill_link"), () -> SkillLinkChecks::run);
    }

    private static void invest(ServerPlayer player) {
        player.setData(PROGRESS, new SkillProgress(SkillProgress.required(16), Map.of(
                Skill.GUN_DAMAGE, 4, Skill.MELEE_DAMAGE, 4, Skill.RELOAD, 4, Skill.STEADINESS, 4)));
    }

    @EventBusSubscriber(modid = "beatjapgun_checks", value = Dist.CLIENT)
    public static final class IntegratedServer {
        @SubscribeEvent
        public static void login(PlayerEvent.PlayerLoggedInEvent event) {
            invest((ServerPlayer) event.getEntity());
        }
    }

    @SuppressWarnings("removal")
    private static void run(GameTestHelper test) {
        var player = test.makeMockServerPlayerInLevel();
        var friend = test.makeMockServerPlayerInLevel();
        for (var p : List.of(player, friend)) {
            GameType.SURVIVAL.updatePlayerAbilities(p.getAbilities());
            p.connection.markClientLoaded();
            p.setNoGravity(true);
        }
        player.setPos(test.absoluteVec(new Vec3(.5, 5, .5)));
        friend.setPos(player.position().add(0, 0, -3));
        var chest = plated();
        var enchants = test.getLevel().registryAccess().lookupOrThrow(Registries.ENCHANTMENT);
        chest.enchant(enchants.getOrThrow(Enchantments.PROTECTION), 4);
        friend.setItemSlot(EquipmentSlot.CHEST, chest);
        friend.doTick();
        var gun = new ItemStack(Armory.gun(BODY));
        player.setItemInHand(HAND, gun);
        gun.enchant(enchants.getOrThrow(GunEnchantment.QUICK_HANDS.key), 2);
        player.getInventory().setItem(1, new ItemStack(BuiltInRegistries.ITEM.getValue(Armory.id("mauser_5_round_clip"))));
        var load = GunLoadout.EMPTY.changeModule(gun, BODY, 0, WorkshopModule.QUICK_RELEASE, MaterialTier.STAR);
        float base = shoot(player, friend);
        int ticks = load.reloadTicks(BODY, gun, player);
        float remaining = ArmorPlates.of(chest).getLast().remaining();
        invest(player);
        friend.setData(PROGRESS, new SkillProgress(SkillProgress.required(4), Map.of(Skill.RESISTANCE, 4)));
        float skilled = shoot(player, friend);
        test.assertTrue(base > 0 && close(skilled, base * 1.8 * .6) && close(remaining, 20.02)
                && close(ArmorPlates.of(chest).getLast().remaining(), .04), "PvP bonuses changed capped plate cost or armor order");
        var other = WeaponBody.HANYANG_88;
        test.assertTrue(ticks == 12 && load.reloadTicks(BODY, gun, player) == 5
                && GunLoadout.EMPTY.reloadTicks(other, new ItemStack(Armory.gun(other)), player) == 9,
                "Clamp equipment first, then round once, including 34 x .65 x .40");
        test.assertTrue(close(HistoricGun.recoilMultiplier(player, gun), .2) && close(SkillLink.spreadMultiplier(player), .4),
                "Recoil and spread must differ even without aiming");
        melee(test, player);
        reset(test, player);
        player.setItemInHand(HAND, gun);
        chest.set(ArmorPlates.PLATES.get(), List.of(new ArmorPlates.Plate(PlateTier.NETHERITE, 40)));
        test.assertTrue(close(shoot(player, friend), base * .6) && load.reloadTicks(BODY, gun, player) == ticks
                && HistoricGun.recoilMultiplier(player, gun) == 1, "Reset did not restore the shooter's original modifiers");
        var players = test.getLevel().getServer().getPlayerList();
        players.remove(player);
        players.remove(friend);
        test.succeed();
    }

    private static ItemStack plated() {
        var chest = new ItemStack(Items.NETHERITE_CHESTPLATE);
        chest.set(ArmorPlates.PLATES.get(), List.of(new ArmorPlates.Plate(PlateTier.NETHERITE, 40)));
        return chest;
    }

    private static float shoot(ServerPlayer player, ServerPlayer friend) {
        friend.setHealth(20);
        var hit = new EntityHitResult(friend, friend.getBoundingBox().getCenter());
        float capped = (float) GunTierEffects.bodyDamage(BODY, MaterialTier.STAR, .3);
        GunCombat.hit(player.level(), player, BODY, player.getEyePosition(), hit, BODY.range, capped, 3);
        return 20 - friend.getHealth();
    }

    private static void melee(GameTestHelper test, ServerPlayer player) {
        var main = test.spawnWithNoFreeWill(EntityTypes.COW, new Vec3(.5, 5, 2.5));
        var side = test.spawnWithNoFreeWill(EntityTypes.COW, new Vec3(1.5, 5, 2.5));
        var chest = plated();
        main.setItemSlot(EquipmentSlot.CHEST, chest);
        side.getAttribute(Attributes.MAX_HEALTH).setBaseValue(64);
        side.setHealth(64);
        player.setItemInHand(HAND, MeleeItems.OFFICER_SWORD.toStack());
        player.getAttribute(Attributes.SWEEPING_DAMAGE_RATIO).setBaseValue(.5);
        player.addEffect(new MobEffectInstance(MobEffects.STRENGTH, 200, 1));
        for (int i = 0; i < 15; i++) player.doTick();
        player.setOnGround(true);
        player.attack(main);
        test.assertTrue(close(ArmorPlates.of(chest).getLast().remaining(), 34) && side.getHealth() == 51,
                "The primary hit should be 18 + max(6, 12), sweep only 1 + (18 + 6) / 2");
        player.removeEffect(MobEffects.STRENGTH);
        side.damageCooldownTime = 0;
        float charge = player.getAttackStrengthScale(.5F);
        player.attack(side);
        test.assertTrue(close(51 - side.getHealth(), 18 * (.2 + .8 * charge * charge) + 12 * charge),
                "Partial swing did not scale the personal bonus with charge");
    }

    private static void reset(GameTestHelper test, ServerPlayer player) {
        var table = new BlockPos(1, 5, 0);
        test.setBlock(table, Blocks.CRAFTING_TABLE);
        var pos = test.absolutePos(table);
        player.setShiftKeyDown(true);
        player.setItemInHand(HAND, new ItemStack(Items.PAPER));
        player.getInventory().setItem(2, new ItemStack(Items.NETHER_STAR));
        player.getInventory().setItem(3, new ItemStack(Items.NETHERITE_INGOT, 8));
        player.gameMode.useItemOn(player, player.level(), player.getMainHandItem(), HAND,
                new BlockHitResult(Vec3.atCenterOf(pos), Direction.UP, pos, false));
        player.containerMenu.clickMenuButton(player, SkillMenu.REQUEST);
        player.containerMenu.clickMenuButton(player, SkillMenu.CONFIRM);
        player.closeContainer();
    }

    private static boolean close(double value, double expected) { return Math.abs(value - expected) < .0001; }
}
