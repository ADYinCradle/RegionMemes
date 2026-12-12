package dev.beatjapgun.checks;

import dev.beatjap.skill.Skill;
import dev.beatjap.skill.SkillMenu;
import dev.beatjap.skill.SkillProgress;
import dev.beatjapgun.armor.ArmorPlates;
import dev.beatjapgun.armor.PlateTier;
import dev.beatjapgun.armory.*;
import dev.beatjapgun.compat.SkillLink;
import dev.beatjapgun.emplaced.*;
import dev.beatjapgun.enchant.GunEnchantment;
import dev.beatjapgun.industry.GunTierEffects;
import dev.beatjapgun.industry.MaterialTier;
import dev.beatjapgun.melee.MeleeItems;
import io.netty.channel.embedded.EmbeddedChannel;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Consumer;
import net.minecraft.commands.arguments.EntityAnchorArgument.Anchor;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.protocol.common.ClientboundCustomPayloadPacket;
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
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.network.registration.NetworkRegistry;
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
        mounted(test, player, friend, gun, chest);
    }

    private static EmplacementBlockEntity station(GameTestHelper test, BlockPos pos, String id) {
        test.setBlock(pos.below(), Blocks.STONE);
        test.setBlock(pos, BuiltInRegistries.BLOCK.getValue(Armory.id(id)), Direction.EAST);
        return test.getBlockEntity(pos, EmplacementBlockEntity.class);
    }

    private static void enter(ServerPlayer player, EmplacementBlockEntity station) {
        player.snapTo(Vec3.atBottomCenterOf(station.getBlockPos().west(2)));
        station.interact(player);
        player.rideTick();
    }

    private static void control(ServerPlayer player, boolean reload) {
        EmplacementSeat.control(player, new Emplacements.Control(player.getVehicle().getId(), reload));
    }

    private static long remaining(GameTestHelper test, EmplacementBlockEntity station) {
        var level = test.getLevel();
        return station.getUpdateTag(level.registryAccess()).getLongOr("reload_end", 0) - level.getGameTime();
    }

    private static void mounted(GameTestHelper test, ServerPlayer player, ServerPlayer friend, ItemStack gun, ItemStack chest) {
        var maxim = station(test, new BlockPos(3, 5, 1), "maxim_type24");
        var hmg = station(test, new BlockPos(3, 5, 4), "type92_hmg");
        var mortar = station(test, new BlockPos(3, 22, 2), "mortar_82");
        var kit = mortar.equipment();
        kit.set(Emplacements.ROUNDS.get(), 1);
        mortar.deploy(kit);
        player.setShiftKeyDown(false);
        player.setItemInHand(HAND, ItemStack.EMPTY);
        player.setItemInHand(InteractionHand.OFF_HAND, gun);
        GunLoadout.of(gun).setRounds(gun, 1);
        var inventory = player.getInventory();
        var clip = inventory.removeItem(1, 1);
        inventory.setItem(4, Armory.RIFLE_AMMO.toStack(3));
        enter(player, maxim);
        control(player, true);
        test.assertTrue(remaining(test, maxim) == 60, "Unskilled operator reload");
        player.stopRiding();

        enter(player, hmg);
        invest(friend);
        friend.setDeltaMovement(Vec3.ZERO);
        friend.snapTo(Vec3.atBottomCenterOf(hmg.getBlockPos().north(2)));
        friend.setItemInHand(InteractionHand.OFF_HAND, clip);
        friend.setItemInHand(HAND, Armory.RIFLE_AMMO.toStack(32));
        hmg.assist(friend, HAND);
        test.assertTrue(remaining(test, hmg) == 16 && friend.getMainHandItem().getCount() == 32,
                "Only the loader's clip and skill apply, no advance payment");
        NetworkRegistry.onMinecraftRegister(player.connection.getConnection(), Set.of(Armory.ShotRecoil.TYPE.id()));
        test.runAfterDelay(18, () -> {
            test.assertTrue(hmg.rounds() == 30 && friend.getMainHandItem().getCount() == 2 && !clip.isEmpty(),
                    "Assisted reload: " + hmg.rounds() + " loaded, " + friend.getMainHandItem() + " left, " + clip
                            + ", occupied=" + hmg.occupied() + ", reloading=" + hmg.reloading() + ", helper offset="
                            + friend.position().subtract(Vec3.atCenterOf(hmg.getBlockPos())));
            chest.set(ArmorPlates.PLATES.get(), List.of(new ArmorPlates.Plate(PlateTier.NETHERITE, 40)));
            var first = mountedHit(test, player, friend, hmg);
            invest(player);
            friend.setData(PROGRESS, new SkillProgress(SkillProgress.required(4), Map.of(Skill.RESISTANCE, 4)));
            test.runAfterDelay(hmg.kind.interval(), () -> {
                var second = mountedHit(test, player, friend, hmg);
                test.assertTrue(first.damage > 0 && close(second.damage, first.damage * 1.8 * .6)
                        && close(ArmorPlates.of(chest).getLast().remaining(), 16.48),
                        "Mounted damage scales once after plates, armor and protection");
                test.assertTrue(first.spread > 0 && close(second.spread, first.spread * .4)
                        && close(second.kick.pitch(), first.kick.pitch() * .2)
                        && close(second.kick.yawLimit(), first.kick.yawLimit() * .2), "Mounted steadiness");
                test.assertTrue(hmg.rounds() == 28 && HistoricGun.heldGunHand(player) == null && GunLoadout.of(gun).rounds() == 1,
                        "Only the occupied station responded");
                player.stopRiding();
                enter(player, maxim);
                control(player, true);
                test.assertTrue(remaining(test, maxim) == 24, "Full personal reload without a clip");
                player.stopRiding();
            });
        });
        test.runAfterDelay(31, () -> {
            mortar(test, player, mortar);
            test.assertTrue(inventory.countItem(Armory.RIFLE_AMMO.get()) == 3, "Cancelled reloads charged reserves");
            var players = test.getLevel().getServer().getPlayerList();
            players.remove(player);
            players.remove(friend);
            test.succeed();
        });
    }

    private record Shot(float damage, double spread, Armory.ShotRecoil kick) {}

    private static Shot mountedHit(GameTestHelper test, ServerPlayer player, ServerPlayer friend, EmplacementBlockEntity station) {
        friend.setHealth(20);
        friend.snapTo(Vec3.atBottomCenterOf(station.getBlockPos().east(5)));
        player.lookAt(Anchor.EYES, friend.getBoundingBox().getCenter());
        var impacts = new ArrayList<EmplacementImpactEvent>();
        Consumer<EmplacementImpactEvent> capture = impacts::add;
        NeoForge.EVENT_BUS.addListener(EmplacementImpactEvent.class, capture);
        try {
            player.getRandom().setSeed(1);
            control(player, false);
        } finally {
            NeoForge.EVENT_BUS.unregister(capture);
        }
        test.assertTrue(impacts.size() == 1, "Expected one impact, got " + impacts.size());
        var hit = impacts.getFirst();
        var direction = hit.impact.getLocation().subtract(hit.origin).normalize();
        double angle = Math.acos(direction.dot(player.getLookAngle().normalize()));
        var channel = (EmbeddedChannel) player.connection.getConnection().channel();
        channel.flushOutbound();
        var kicks = new ArrayList<Armory.ShotRecoil>();
        for (Object p; (p = channel.readOutbound()) != null; )
            if (p instanceof ClientboundCustomPayloadPacket packet && packet.payload() instanceof Armory.ShotRecoil kick)
                kicks.add(kick);
        test.assertTrue(kicks.size() == 1, "Expected one recoil packet, got " + kicks.size());
        return new Shot(20 - friend.getHealth(), angle, kicks.getFirst());
    }

    private static void mortar(GameTestHelper test, ServerPlayer player, EmplacementBlockEntity mortar) {
        enter(player, mortar);
        var ground = mortar.getBlockPos().east(14).below();
        test.getLevel().setBlockAndUpdate(ground, Blocks.BEDROCK.defaultBlockState());
        player.lookAt(Anchor.EYES, Vec3.atBottomCenterOf(ground.above()));
        var aim = EmplacementAim.trace(player, mortar);
        test.assertTrue(aim.valid(), "Expected a loaded arc, got " + aim.error());
        var arc = aim.arc();
        var point = arc.get(arc.size() * 2 / 3);
        var target = test.spawnWithNoFreeWill(EntityTypes.COW, test.relativeVec(point.add(0, -.6, 0)));
        target.getAttribute(Attributes.MAX_HEALTH).setBaseValue(200);
        target.setHealth(200);
        control(player, false);
        player.getInventory().setItem(5, new ItemStack(mortar.kind.ammo()));
        control(player, true);
        test.assertTrue(target.getHealth() == 88 && remaining(test, mortar) == 80, "Mortar inherited personal bonuses");
        target.discard();
        test.getLevel().removeBlock(ground, false);
        player.stopRiding();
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
