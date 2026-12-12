package dev.tides;

import java.util.Locale;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.tutorial.TutorialSteps;
import net.minecraft.commands.Commands;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.gamerules.GameRules;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.tick.EntityTickEvent;

/** Single-player playtest only. This source set is excluded from release builds. */
@EventBusSubscriber(modid = Tides.MOD_ID, value = Dist.CLIENT)
public final class TrialClient {
    private static final String WORLD = "静海试战-" + UUID.randomUUID();
    private static boolean creating, ready, paused;
    private static CompletableFuture<Void> loading;
    private static UUID playerId;
    private static long started;
    private static WhaleEmpress opponent;
    private static int attempt;
    private static Move lastShot;

    private static void buff(ServerPlayer player, Holder<MobEffect> effect, int amplifier) {
        player.addEffect(new MobEffectInstance(effect, MobEffectInstance.INFINITE_DURATION, amplifier, false, false, true));
    }

    private static boolean inTrial(ServerPlayer player) {
        return player.getUUID().equals(playerId)
                && WORLD.equals(player.level().getServer().getWorldData().getLevelName());
    }

    private static void prepare(ServerPlayer p) {
        if (!inTrial(p) || !p.isAlive()) return;
        if (p.level().dimension() == Arena.DIMENSION && !Arena.leave(p)) return;
        p.setGameMode(GameType.SURVIVAL);
        if (!Arena.enter(p)) throw new IllegalStateException("Cannot enter the trial arena");
        p.level().getGameRules().set(GameRules.KEEP_INVENTORY, true, p.level().getServer());
        p.setHealth(p.getMaxHealth());
        p.setInvulnerableTime(0);
        p.getFoodData().setFoodLevel(20);
        p.getFoodData().setSaturation(5);
        p.getInventory().setSelectedSlot(0);
        p.getInventory().setItem(0, new ItemStack(Items.DIAMOND_SWORD));
        p.setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.DIAMOND_HELMET));
        p.setItemSlot(EquipmentSlot.CHEST, new ItemStack(Items.DIAMOND_CHESTPLATE));
        p.setItemSlot(EquipmentSlot.LEGS, new ItemStack(Items.DIAMOND_LEGGINGS));
        p.setItemSlot(EquipmentSlot.FEET, new ItemStack(Items.DIAMOND_BOOTS));
        for (int i = 1; i <= 10; i++) {
            p.getInventory().setItem(i, PotionContents.createItemStack(Items.SPLASH_POTION, Potions.STRONG_HEALING));
        }
        buff(p, MobEffects.STRENGTH, 2);
        buff(p, MobEffects.REGENERATION, 0);
        buff(p, MobEffects.RESISTANCE, 0);
        opponent = p.level().getEntities(Tides.BOSS.get(), WhaleEmpress::isAlive).getFirst();
        started = p.level().getGameTime();
        attempt++;
        lastShot = null;
        p.sendSystemMessage(Component.literal("静海试战  ·  左 Alt 翻滚  ·  输入 /retry 满状态重新挑战"));
    }

    private static int potions(Player player) {
        int total = 0;
        for (int i = 0; i < player.getInventory().getContainerSize(); i++) {
            var stack = player.getInventory().getItem(i);
            var potion = stack.get(DataComponents.POTION_CONTENTS);
            if (stack.is(Items.SPLASH_POTION) && potion != null && potion.is(Potions.STRONG_HEALING))
                total += stack.getCount();
        }
        return total;
    }

    private static boolean has(Player p, Holder<MobEffect> effect, int amplifier) {
        var active = p.getEffect(effect);
        return active != null && active.isInfiniteDuration() && active.getAmplifier() == amplifier;
    }

    @SubscribeEvent
    public static void commands(RegisterCommandsEvent event) {
        event.getDispatcher().register(Commands.literal("retry").executes(ctx -> {
            var p = ctx.getSource().getPlayerOrException();
            if (!inTrial(p)) return 0;
            prepare(p);
            return 1;
        }));
    }

    @SubscribeEvent
    public static void shot(EntityTickEvent.Post event) {
        // A bolt can land after the caster has already started another move.
        if (event.getEntity() != opponent) return;
        Move move = opponent.move();
        int age = opponent.moveAge();
        if ((move == Move.FAN || move == Move.VOLLEY)
                && (age == move.hit || age == move.second || age == move.third)) lastShot = move;
    }

    @SubscribeEvent
    public static void damage(LivingDamageEvent.Post event) {
        // The fatal hit reaches Post after LivingDeathEvent has cleared opponent.
        if (!(event.getEntity() instanceof ServerPlayer p) || !inTrial(p) || p.level().dimension() != Arena.DIMENSION
                || !(event.getSource().getEntity() instanceof WhaleEmpress boss)) return;
        Move move = boss.move();
        // TideBolt is the only positioned source dealing 25 raw damage on Normal.
        if (lastShot != null && event.getSource().sourcePositionRaw() != null && event.getOriginalDamage() == 25)
            move = lastShot;
        System.out.println(String.format(Locale.ROOT,
                "Trial hit attempt=%d time=%.2fs Deepseek phase=%d move=%s raw=%.3f damage=%.3f hp=%.3f/%.0f",
                attempt, (p.level().getGameTime() - started) / 20.0, boss.phase(), move, event.getOriginalDamage(),
                event.getHealthDamage(), p.getHealth(), p.getMaxHealth()));
    }

    @SubscribeEvent
    public static void result(LivingDeathEvent event) {
        if (opponent == null || event.getEntity().level() != opponent.level()) return;
        var p = opponent.level().getServer().getPlayerList().getPlayer(playerId);
        if (p == null || !inTrial(p) || event.getEntity() != p && event.getEntity() != opponent) return;
        var report = String.format(Locale.ROOT, "%s  ·  %.1f 秒  ·  生命 %.1f/20  ·  Deepseek %.1f/520  ·  剩余药水 %d 瓶  ·  /retry 重开",
                event.getEntity() == opponent ? "挑战成功" : "挑战失败", (p.level().getGameTime() - started) / 20.0,
                p.getHealth(), opponent.getHealth(), potions(p));
        p.sendSystemMessage(Component.literal(report));
        System.out.println("Trial result attempt=" + attempt + " " + report);
        opponent = null;
    }

    @SubscribeEvent
    public static void tick(ClientTickEvent.Post event) {
        if (!Boolean.getBoolean("tides.trial") || paused) return;
        var mc = Minecraft.getInstance();
        if (!mc.isGameLoadFinished() || mc.gui.overlay() != null) return;
        if (!creating) {
            creating = true;
            mc.options.pauseOnLostFocus = false;
            mc.options.tutorialStep = TutorialSteps.NONE;
            mc.options.setCameraType(CameraType.FIRST_PERSON);
            var settings = new LevelSettings(WORLD, GameType.SURVIVAL, LevelSettings.DifficultySettings.DEFAULT,
                    true, WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel(WORLD, settings, WorldOptions.testWorldWithRandomSeed(),
                    WorldPresets::createTestWorldDimensions, mc.gui.screen());
            return;
        }
        if (ready) {
            if (mc.isPaused()) {
                System.out.println("TRIAL PAUSED - resume with Esc");
                paused = true;
            }
            return;
        }
        var p = mc.player;
        var server = mc.getSingleplayerServer();
        if (p == null || server == null || mc.level == null || mc.gui.screen() != null) return;
        if (loading == null) {
            playerId = p.getUUID();
            loading = server.submit(() -> prepare(server.getPlayerList().getPlayer(playerId)));
            return;
        }
        if (!loading.isDone()) return;
        loading.join();
        if (mc.level.dimension() != Arena.DIMENSION || !p.getMainHandItem().is(Items.DIAMOND_SWORD)
                || p.getArmorValue() != 20 || potions(p) != 10 || p.getHealth() != 20 || !has(p, MobEffects.STRENGTH, 2)
                || !has(p, MobEffects.REGENERATION, 0) || !has(p, MobEffects.RESISTANCE, 0)
                || mc.level.getDifficulty() != Difficulty.NORMAL || p.isCreative() || p.isSpectator()) return;
        var bosses = mc.level.getEntitiesOfClass(WhaleEmpress.class, p.getBoundingBox().inflate(48), WhaleEmpress::isAlive);
        if (bosses.size() != 1 || bosses.getFirst().getHealth() != 520) return;
        mc.options.pauseOnLostFocus = true;
        ready = true;
        mc.pauseGame(false);
        System.out.println("TRIAL READY survival normal, HP 20, diamond armour 20, sword, splash strong healing x10, "
                + "infinite strength III / regeneration I / resistance I, Deepseek HP 520");
    }
}
