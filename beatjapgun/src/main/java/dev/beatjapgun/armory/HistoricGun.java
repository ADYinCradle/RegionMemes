package dev.beatjapgun.armory;

import dev.beatjapgun.compat.SkillLink;
import dev.beatjapgun.emplaced.EmplacementSeat;
import dev.beatjapgun.enchant.GunEnchantConfig;
import dev.beatjapgun.enchant.GunEnchantment;
import dev.beatjapgun.industry.FittingStats;
import dev.beatjapgun.industry.GunTierEffects;
import dev.beatjapgun.industry.MaterialTier;
import dev.beatjapgun.melee.BayonetStrike;
import java.util.EnumMap;
import java.util.Map;
import java.util.WeakHashMap;
import java.util.function.Consumer;
import net.minecraft.ChatFormatting;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.stats.Stats;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.SwingAnimation;
import net.minecraft.world.item.component.TooltipDisplay;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.gameevent.GameEvent;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import org.jspecify.annotations.Nullable;

public final class HistoricGun extends Item {
    public static final int STEADY_TICKS = 6;
    private static final int RAISE_TICKS = 4, BRACE_TICKS = 10;
    public final WeaponBody body;
    // Reload progress belongs to the current player and hand, never to a saved or dropped item.
    private record Reload(InteractionHand hand, ItemStack stack, long finish) {}
    private static final Map<Player, Reload> RELOADS = new WeakHashMap<>();
    private static final Map<Player, Handling> HANDLING = new WeakHashMap<>();

    private static final class Handling {
        final Map<WeaponBody, Long> nextShot = new EnumMap<>(WeaponBody.class);
        final RaiseDelay raise = new RaiseDelay();
        long lastShot = Long.MIN_VALUE;
        double nextMelee;
        ItemStack lastGun = ItemStack.EMPTY;
        ItemStack resting = ItemStack.EMPTY;
        int burst, steadyTicks, braceTicks;
    }

    public static final class RaiseDelay {
        private int slot = -1;
        private ItemStack previous = ItemStack.EMPTY;
        private long readyAt;

        public boolean ready(Player player) {
            int selected = player.getInventory().getSelectedSlot();
            var current = player.getMainHandItem();
            long now = player.level().getGameTime();
            if (slot != selected && previous != current && previous.getItem() instanceof HistoricGun
                    && current.getItem() instanceof HistoricGun) {
                var sling = GunLoadout.of(current).highestTier(WorkshopModule.SLING);
                readyAt = now + Math.round(RAISE_TICKS * (sling == null ? 1 : FittingStats.of(sling).slingSwapTime()));
            } else if (!(current.getItem() instanceof HistoricGun)) {
                readyAt = now;
            }
            slot = selected;
            previous = current;
            return now >= readyAt;
        }
    }

    HistoricGun(Properties properties, WeaponBody body) {
        super(properties.durability(body.durability).setNoCombineRepair()
                .enchantable(GunTierEffects.enchantability(MaterialTier.FACTORY))
                .component(DataComponents.ENCHANTMENT_GLINT_OVERRIDE, false)
                .component(DataComponents.CUSTOM_MODEL_DATA, GunLoadout.FACTORY_MODEL));
        this.body = body;
    }

    @Override
    public boolean supportsEnchantment(ItemStack stack, Holder<Enchantment> enchantment) {
        return enchantment.is(Enchantments.LOOTING) || super.supportsEnchantment(stack, enchantment);
    }

    @Override
    public void inventoryTick(ItemStack stack, ServerLevel level, Entity owner, @Nullable EquipmentSlot slot) {
        if (owner instanceof Player player) refundOverflow(player, stack);
        var legacy = stack.get(Armory.PROTOTYPE_PARTS.get());
        if (legacy != null) {
            stack.remove(Armory.PROTOTYPE_PARTS.get());
            int oldBase = body == WeaponBody.C96 ? 96 : 144;
            long ironParts = legacy.values().stream().filter("iron"::equals).count();
            int oldMax = oldBase + 64 * (int) ironParts;
            var tier = MaterialTier.of(stack);
            GunTierEffects.rescaleWear(stack, oldMax, GunTierEffects.maxDamage(body, tier));
            GunTierEffects.apply(stack, tier, level.registryAccess());
            stack.remove(DataComponents.USE_COOLDOWN);
        }
        GunTierEffects.inventoryTick(stack, body, level);
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext context, TooltipDisplay display,
                                Consumer<Component> text, TooltipFlag flag) {
        var tier = Component.translatable("material_tier.beatjapgun." + MaterialTier.of(stack).getSerializedName());
        text.accept(Component.translatable("armory.beatjapgun.material_tier", tier).withStyle(ChatFormatting.GRAY));
    }

    private GunLoadout refundOverflow(Player player, ItemStack stack) {
        var load = GunLoadout.of(stack);
        int capacity = load.capacity(body, stack);
        if (load.rounds() <= capacity) return load;
        load.setRounds(stack, capacity);
        WorkshopInventory.give(player, new ItemStack(Armory.ammoFor(stack), load.rounds() - capacity));
        return GunLoadout.of(stack);
    }

    public static boolean startReload(Player player, InteractionHand hand) {
        return startReload(player, hand, true);
    }

    private static boolean startReload(Player player, InteractionHand hand, boolean manual) {
        if (!(player.level() instanceof ServerLevel level) || !player.isAlive() || player.isSpectator()
                || player.containerMenu != player.inventoryMenu || RELOADS.containsKey(player)) return false;
        var stack = player.getItemInHand(hand);
        if (!(stack.getItem() instanceof HistoricGun gun)) return false;
        var state = gun.refundOverflow(player, stack);
        if (state.rounds() >= state.capacity(gun.body, stack)) return false;
        if (!Armory.hasReserve(player, stack)) {
            if (manual) player.sendOverlayMessage(Component.translatable("armory.beatjapgun.no_reserve",
                    Armory.ammoFor(stack).getDefaultInstance().getHoverName()));
            return false;
        }
        int ticks = state.reloadTicks(gun.body, stack, player);
        RELOADS.put(player, new Reload(hand, stack, level.getGameTime() + ticks));
        player.sendOverlayMessage(Component.translatable("armory.beatjapgun.reloading", gun.body.title()));
        level.playSound(null, player.blockPosition(), SoundEvents.IRON_TRAPDOOR_OPEN, SoundSource.PLAYERS, 0.45F, 1.6F);
        return true;
    }

    static void onPlayerTick(PlayerTickEvent.Post event) {
        var player = event.getEntity();
        if (!(player.level() instanceof ServerLevel level)) return;
        var handling = HANDLING.computeIfAbsent(player, ignored -> new Handling());
        handling.raise.ready(player);
        handling.steadyTicks = canSteady(player) ? Math.min(handling.steadyTicks + 1, player.getTicksUsingItem()) : 0;
        var hand = heldGunHand(player);
        var resting = hand != null && canBrace(player) ? player.getItemInHand(hand) : ItemStack.EMPTY;
        handling.braceTicks = resting.isEmpty() ? 0 : resting == handling.resting ? handling.braceTicks + 1 : 1;
        handling.resting = resting;
        Reload job = RELOADS.get(player);
        if (job == null) return;
        if (!player.isAlive() || player.isSpectator() || player.containerMenu != player.inventoryMenu
                || player.getItemInHand(job.hand()) != job.stack() || !(job.stack().getItem() instanceof HistoricGun gun)) {
            RELOADS.remove(player);
            return;
        }
        if (level.getGameTime() < job.finish()) return;
        RELOADS.remove(player);
        var state = GunLoadout.of(job.stack());
        int capacity = state.capacity(gun.body, job.stack());
        int needed = Math.max(0, capacity - state.rounds());
        int added = WorkshopInventory.take(player, Armory.LEGACY_ROUND.get(), needed);
        if (added < needed) added += WorkshopInventory.take(player, Armory.ammoFor(job.stack()), needed - added);
        state.setRounds(job.stack(), state.rounds() + added);
        player.sendOverlayMessage(Component.translatable("armory.beatjapgun.ammo_count", state.rounds() + added, capacity));
        level.playSound(null, player.blockPosition(), SoundEvents.IRON_TRAPDOOR_CLOSE, SoundSource.PLAYERS, 0.45F, 1.6F);
    }

    @Override
    public int getUseDuration(ItemStack stack, LivingEntity user) { return 72000; }

    @Override
    public InteractionResult use(Level level, Player player, InteractionHand hand) {
        if (hasOffhandShield(player)) return InteractionResult.PASS;
        player.startUsingItem(hand);
        return InteractionResult.CONSUME;
    }

    public static @Nullable InteractionHand heldGunHand(Player player) {
        if (player.getVehicle() instanceof EmplacementSeat) return null;
        if (player.isUsingItem() && player.getUseItem().getItem() instanceof HistoricGun) return player.getUsedItemHand();
        if (player.getMainHandItem().getItem() instanceof HistoricGun) return InteractionHand.MAIN_HAND;
        return player.getOffhandItem().getItem() instanceof HistoricGun ? InteractionHand.OFF_HAND : null;
    }

    private static boolean hasOffhandShield(Player player) {
        return player.getOffhandItem().has(DataComponents.BLOCKS_ATTACKS);
    }

    public static boolean isAiming(Player player) {
        return player.isUsingItem() && player.getUseItem().getItem() instanceof HistoricGun && !hasOffhandShield(player);
    }

    public static boolean canSteady(Player player) {
        return isAiming(player) && player.getUseItem().getItem() instanceof HistoricGun gun
                && gun.body.type == WeaponBody.GunType.BOLT_ACTION_RIFLE && player.onGround() && !moving(player);
    }

    private static boolean moving(Player player) {
        return player.hasMovedHorizontallyRecently() || player.getKnownMovement().horizontalDistanceSqr() > 1e-6;
    }

    private static boolean canBrace(Player player) {
        return player.isShiftKeyDown() && !moving(player) && Math.abs(player.getKnownMovement().y) < .001;
    }

    public static float recoilMultiplier(Player player, ItemStack stack) {
        var load = GunLoadout.of(stack);
        float scale = isAiming(player) ? load.scopeSwayMultiplier() * (float) GunEnchantConfig.steadyMultiplier(stack) : 1;
        var bipod = deployedBipod(player, stack, load);
        if (bipod != null) scale *= (float) bipod.recoil();
        return (float) (scale * SkillLink.recoilMultiplier(player));
    }

    private static FittingStats.@Nullable Bipod deployedBipod(Player player, ItemStack stack, GunLoadout load) {
        var tier = load.highestTier(WorkshopModule.BIPOD);
        if (tier == null || !canBrace(player)) return null;
        var bipod = FittingStats.of(tier).bipod();
        var handling = HANDLING.get(player);
        int ticks = handling != null && handling.resting == stack ? handling.braceTicks : 0;
        return ticks >= Math.round(BRACE_TICKS * bipod.setupTime()) ? bipod : null;
    }

    public static boolean canFire(Player player, WeaponBody body) {
        return !player.isUsingItem() || isAiming(player)
                || (body.type.oneHanded && player.getUsedItemHand() == InteractionHand.OFF_HAND && hasOffhandShield(player));
    }

    public static boolean shoot(Player player, float pitch, float yaw, boolean stoppedSprint) {
        if (!(player.level() instanceof ServerLevel level) || !player.isAlive() || player.isSpectator()
                || player.containerMenu != player.inventoryMenu || RELOADS.containsKey(player)
                || !Float.isFinite(pitch) || Math.abs(pitch) > 90 || !Float.isFinite(yaw)) return false;
        var hand = heldGunHand(player);
        if (hand == null) return false;
        var stack = player.getItemInHand(hand);
        if (!(stack.getItem() instanceof HistoricGun gun) || !canFire(player, gun.body)) return false;
        var handling = HANDLING.computeIfAbsent(player, ignored -> new Handling());
        if (hand == InteractionHand.MAIN_HAND && !handling.raise.ready(player)) return false;
        long now = level.getGameTime();
        if (now < handling.nextShot.getOrDefault(gun.body, Long.MIN_VALUE)) return false;
        var load = gun.refundOverflow(player, stack);
        if (load.rounds() == 0) {
            if (load.has(WorkshopModule.QUICK_RELEASE) && startReload(player, hand, false)) return false;
            handling.nextShot.put(gun.body, now + gun.body.interval);
            player.sendOverlayMessage(Component.translatable("armory.beatjapgun.empty_chamber", Component.keybind(Armory.RELOAD_KEY)));
            return false;
        }

        boolean sprinted = stoppedSprint || player.isSprinting();
        if (player.isSprinting()) player.setSprinting(false);
        handling.nextShot.put(gun.body, now + gun.body.interval);
        handling.burst = handling.lastGun == stack && handling.lastShot > now - 8 ? Math.min(handling.burst + 1, 10) : 0;
        handling.lastGun = stack;
        handling.lastShot = now;
        double angle = gun.body.type.spread + handling.burst * .4;
        if (gun.body == WeaponBody.ZHONGZHENG_RIFLE) angle *= .8;
        if (isAiming(player)) {
            angle *= .25 * GunEnchantConfig.steadyMultiplier(stack);
            if (load.has(WorkshopModule.SCOPE)) angle *= .1;
            if (handling.steadyTicks >= STEADY_TICKS && canSteady(player)) angle *= .5;
        }
        handling.steadyTicks = 0;
        if (player.isCrouching()) angle *= .7;
        if (moving(player)) angle *= 1.5;
        if (!player.onGround()) angle *= 3;
        if (sprinted) angle *= 2;
        angle *= SkillLink.spreadMultiplier(player);
        Vec3 look = Entity.calculateViewVector(pitch, Mth.wrapDegrees(yaw));
        gun.fire(level, player, hand, stack, load, look, GunCombat.spread(look, angle, MaterialTier.of(stack), player.getRandom()));
        if (!stack.isEmpty() && load.has(WorkshopModule.QUICK_RELEASE) && GunLoadout.of(stack).rounds() == 0)
            startReload(player, hand, false);
        return true;
    }

    public static void melee(Player player) {
        if (!(player.level() instanceof ServerLevel level) || !player.isAlive() || player.isSpectator()
                || player.containerMenu != player.inventoryMenu) return;
        var hand = heldGunHand(player);
        if (hand == null) return;
        var handling = HANDLING.computeIfAbsent(player, ignored -> new Handling());
        long now = level.getGameTime();
        if (now < handling.nextMelee) return;
        var stack = player.getItemInHand(hand);
        var load = GunLoadout.of(stack);
        var tier = load.highestTier(WorkshopModule.BAYONET);
        var blade = tier == null ? null : FittingStats.of(tier).bayonet();
        // Carry sub-tick time across consecutive strikes, never bank idle time.
        double start = now - handling.nextMelee < 1 ? handling.nextMelee : now;
        handling.nextMelee = start + (blade == null ? 10 : 20 / blade.attackSpeed());
        player.swing(hand, SwingAnimation.DEFAULT, true);
        var hit = GunCombat.trace(player, player.getEyePosition(), player.getLookAngle(),
                blade == null ? player.entityInteractionRange() : blade.reach());
        if (hit instanceof EntityHitResult entityHit) {
            var target = entityHit.getEntity();
            if (!target.isAttackable() || (target instanceof Player other && !player.canHarmPlayer(other))) return;
            if (blade == null) target.hurtServer(level, level.damageSources().playerAttack(player), 3 + SkillLink.flatMeleeBonus(player));
            else BayonetStrike.hit(level, player, target, blade, deployedBipod(player, stack, load) != null);
        }
    }

    private void fire(ServerLevel level, Player player, InteractionHand hand, ItemStack stack, GunLoadout load,
                      Vec3 look, Vec3 direction) {
        double chance = GunEnchantConfig.saveChance(stack);
        int rounds = load.rounds();
        if (chance == 0 || player.getRandom().nextFloat() >= chance) {
            rounds--;
            load.setRounds(stack, rounds);
        }
        Vec3 eye = player.getEyePosition();
        var hit = GunCombat.fire(level, player, stack, body, load, eye, direction);
        if (hit.getType() != HitResult.Type.MISS) {
            Vec3 end = hit.getLocation();
            level.sendParticles(ParticleTypes.CRIT, end.x, end.y, end.z, 4, .06, .06, .06, .035);
        }
        Vec3 flash = eye.add(look.scale(.65)).add(0, -.12, 0);
        level.sendParticles(ParticleTypes.ELECTRIC_SPARK, flash.x, flash.y, flash.z, 2, .025, .025, .025, .025);
        float volume = GunEnchantment.SUPPRESSED.level(stack) > 0 ? (float) GunEnchantConfig.suppressedVolume()
                : body == WeaponBody.TYPE_38 ? 1.5F : 2F;
        level.playSound(null, player.getX(), player.getY(), player.getZ(), SoundEvents.FIREWORK_ROCKET_BLAST,
                SoundSource.PLAYERS, volume,
                body == WeaponBody.TYPE_100 ? 1.55F : body == WeaponBody.C96 ? 1.35F : 1.05F);
        player.gameEvent(GameEvent.PROJECTILE_SHOOT);
        player.awardStat(Stats.ITEM_USED.get(this));
        player.sendOverlayMessage(Component.translatable("armory.beatjapgun.ammo_count", rounds, load.capacity(body, stack)));
        GunTierEffects.recordShot(stack, level.getGameTime());
        stack.hurtAndBreak(1, player, hand);
    }
}
