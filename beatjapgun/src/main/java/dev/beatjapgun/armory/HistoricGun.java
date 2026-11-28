package dev.beatjapgun.armory;

import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.stats.Stats;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.gameevent.GameEvent;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import org.jspecify.annotations.Nullable;

public final class HistoricGun extends Item {
    private static final ResourceKey<DamageType> SHOT = ResourceKey.create(Registries.DAMAGE_TYPE, Armory.id("workshop_shot"));
    public final WeaponBody body;
    // Reload progress belongs to the current player and hand, never to a saved or dropped item.
    private record Reload(InteractionHand hand, ItemStack stack, long finish) {}
    private static final Map<Player, Reload> RELOADS = new WeakHashMap<>();

    HistoricGun(Properties properties, WeaponBody body) {
        super(properties.durability(body.durability).setNoCombineRepair());
        this.body = body;
    }

    @Override
    public void inventoryTick(ItemStack stack, ServerLevel level, Entity owner, @Nullable EquipmentSlot slot) {
        var legacy = stack.get(Armory.PROTOTYPE_PARTS.get());
        if (legacy == null) return;
        stack.remove(Armory.PROTOTYPE_PARTS.get());
        int oldBase = body == WeaponBody.C96 ? 96 : 144;
        long ironParts = legacy.values().stream().filter("iron"::equals).count();
        int oldMax = oldBase + 64 * (int) ironParts;
        int wear = Math.round((float) stack.getDamageValue() * body.durability / oldMax);
        stack.set(DataComponents.MAX_DAMAGE, body.durability);
        stack.setDamageValue(Math.min(wear, body.durability - 1));
        stack.remove(DataComponents.USE_COOLDOWN);
    }

    public static boolean startReload(Player player, InteractionHand hand) {
        return startReload(player, hand, true);
    }

    private static boolean startReload(Player player, InteractionHand hand, boolean manual) {
        if (!(player.level() instanceof ServerLevel level) || !player.isAlive() || player.isSpectator()
                || player.containerMenu != player.inventoryMenu || RELOADS.containsKey(player)) return false;
        var stack = player.getItemInHand(hand);
        if (!(stack.getItem() instanceof HistoricGun gun)) return false;
        var state = GunLoadout.of(stack);
        if (state.rounds() >= state.capacity(gun.body)) return false;
        if (!player.hasInfiniteMaterials() && player.getInventory().countItem(Armory.AMMO.get()) == 0) {
            if (manual) player.sendOverlayMessage(Component.translatable("armory.beatjapgun.no_reserve"));
            return false;
        }
        RELOADS.put(player, new Reload(hand, stack, level.getGameTime() + state.reloadTicks(gun.body)));
        player.sendOverlayMessage(Component.translatable("armory.beatjapgun.reloading", gun.body.title()));
        level.playSound(null, player.blockPosition(), SoundEvents.IRON_TRAPDOOR_OPEN, SoundSource.PLAYERS, 0.45F, 1.6F);
        return true;
    }

    static void onPlayerTick(PlayerTickEvent.Post event) {
        var player = event.getEntity();
        if (!(player.level() instanceof ServerLevel level)) return;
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
        int capacity = state.capacity(gun.body);
        int added = WorkshopInventory.take(player, Armory.AMMO.get(), Math.max(0, capacity - state.rounds()));
        state.setRounds(job.stack(), state.rounds() + added);
        player.sendOverlayMessage(Component.translatable("armory.beatjapgun.ammo_count", state.rounds() + added, capacity));
        level.playSound(null, player.blockPosition(), SoundEvents.IRON_TRAPDOOR_CLOSE, SoundSource.PLAYERS, 0.45F, 1.6F);
    }

    @Override
    public int getUseDuration(ItemStack stack, LivingEntity user) { return 72000; }

    @Override
    public InteractionResult use(Level level, Player player, InteractionHand hand) {
        var stack = player.getItemInHand(hand);
        var state = GunLoadout.of(stack);
        boolean scoped = state.has(WorkshopModule.SCOPE);
        boolean automatic = state.has(WorkshopModule.QUICK_RELEASE);
        if (!scoped && !automatic && state.rounds() == 0) {
            if (level instanceof ServerLevel && !RELOADS.containsKey(player))
                player.sendOverlayMessage(Component.translatable("armory.beatjapgun.empty_chamber", Component.keybind(Armory.RELOAD_KEY)));
            return InteractionResult.FAIL;
        }
        player.startUsingItem(hand);
        if (level instanceof ServerLevel server) heldTick(server, player, hand, stack);
        return InteractionResult.CONSUME;
    }

    @Override
    public void onUseTick(Level level, LivingEntity user, ItemStack stack, int remaining) {
        if (level instanceof ServerLevel server && user instanceof Player player)
            heldTick(server, player, player.getUsedItemHand(), stack);
    }

    private void heldTick(ServerLevel level, Player player, InteractionHand hand, ItemStack stack) {
        if (RELOADS.containsKey(player)) return;
        var state = GunLoadout.of(stack);
        boolean scoped = state.has(WorkshopModule.SCOPE);
        if (state.rounds() > 0 && !scoped && !player.getCooldowns().isOnCooldown(stack)) {
            fire(level, player, hand, stack);
            if (stack.isEmpty()) {
                player.stopUsingItem();
                return;
            }
        }
        if (GunLoadout.of(stack).rounds() == 0) {
            if (state.has(WorkshopModule.QUICK_RELEASE)) startReload(player, hand, false);
            else if (!scoped) player.stopUsingItem();
        }
    }

    // Uses the same authoritative ammunition, cooldown, reload and hit checks as held fire.
    public static boolean shootScoped(Player player) {
        if (!(player.level() instanceof ServerLevel level) || !player.isAlive() || player.isSpectator()
                || player.containerMenu != player.inventoryMenu || RELOADS.containsKey(player)) return false;
        var hand = player.isUsingItem() ? player.getUsedItemHand() : InteractionHand.MAIN_HAND;
        var stack = player.getItemInHand(hand);
        if (!(stack.getItem() instanceof HistoricGun gun)) return false;
        var state = GunLoadout.of(stack);
        if (!state.has(WorkshopModule.SCOPE) || state.rounds() == 0 || player.getCooldowns().isOnCooldown(stack)) return false;
        gun.fire(level, player, hand, stack);
        if (!stack.isEmpty() && player.isUsingItem() && GunLoadout.of(stack).rounds() == 0 && state.has(WorkshopModule.QUICK_RELEASE))
            startReload(player, hand, false);
        return true;
    }

    private void fire(ServerLevel level, Player player, InteractionHand hand, ItemStack stack) {
        var load = GunLoadout.of(stack);
        load.setRounds(stack, load.rounds() - 1);
        player.getCooldowns().addCooldown(stack, body.interval);
        Vec3 eye = player.getEyePosition(), look = player.getLookAngle();
        var blockHit = level.clipIncludingBorder(new ClipContext(eye, eye.add(look.scale(load.range(body))),
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
        Vec3 end = blockHit.getLocation();
        var hit = ProjectileUtil.getEntityHitResult(level, player, eye, end, new AABB(eye, end).inflate(1),
                entity -> entity.canBeHitByProjectile() && !entity.isSpectator() && !player.isPassengerOfSameVehicle(entity), 0);
        if (hit != null) {
            var target = hit.getEntity();
            if (!(target instanceof Player other) || player.canHarmPlayer(other))
                target.hurtServer(level, level.damageSources().source(SHOT, player, player), load.damage(body, target));
            end = hit.getLocation();
        }
        if (hit != null || blockHit.getType() == HitResult.Type.BLOCK) {
            level.sendParticles(ParticleTypes.CRIT, end.x, end.y, end.z, 4, .06, .06, .06, .035);
        }
        Vec3 flash = eye.add(look.scale(.65)).add(0, -.12, 0);
        level.sendParticles(ParticleTypes.ELECTRIC_SPARK, flash.x, flash.y, flash.z, 2, .025, .025, .025, .025);
        level.playSound(null, player.getX(), player.getY(), player.getZ(), SoundEvents.FIREWORK_ROCKET_BLAST,
                SoundSource.PLAYERS, .65F, body == WeaponBody.TYPE_100 ? 1.55F : body == WeaponBody.C96 ? 1.35F : 1.05F);
        player.gameEvent(GameEvent.PROJECTILE_SHOOT);
        player.awardStat(Stats.ITEM_USED.get(this));
        player.sendOverlayMessage(Component.translatable("armory.beatjapgun.ammo_count", load.rounds()-1, load.capacity(body)));
        stack.hurtAndBreak(1, player, hand);
    }
}
