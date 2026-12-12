package dev.beatjapgun.emplaced;

import dev.beatjapgun.emplaced.EmplacementConfig.Kind;
import java.util.HashSet;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.TagKey;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ServerExplosion;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.Tags;
import net.neoforged.neoforge.event.EventHooks;
import net.neoforged.neoforge.event.level.ExplosionEvent;
import org.jspecify.annotations.Nullable;

final class EmplacementBlast extends DamageSource {
    private static final Set<String> FIELD_BLOCKS = Set.of("sandbag", "sandbag_slab", "barbed_wire", "cheval_de_frise");
    private static final Identifier AMMO_CRATE = Identifier.fromNamespaceAndPath("beatjap", "ammo_crate");
    private static final TagKey<Block> FORTIFICATIONS = TagKey.create(Registries.BLOCK,
            Identifier.fromNamespaceAndPath("beatjap", "fortifications"));
    private static final TagKey<Block> REINFORCED = TagKey.create(Registries.BLOCK,
            Identifier.fromNamespaceAndPath("beatjap", "reinforced_concrete"));
    private final EmplacementImpactEvent shot;
    private final ItemStack kit;
    private final float damage;
    private final @Nullable Player builder;

    private EmplacementBlast(ServerLevel level, EmplacementImpactEvent shot, ItemStack kit, float damage) {
        super(level.registryAccess().lookupOrThrow(Registries.DAMAGE_TYPE).getOrThrow(
                        shot.operator instanceof Player ? DamageTypes.PLAYER_EXPLOSION : DamageTypes.EXPLOSION),
                null, shot.operator);
        this.shot = shot;
        this.kit = kit;
        this.damage = damage;
        builder = shot.operator instanceof Player player && player.mayBuild() && EmplacementConfig.TERRAIN.get() ? player : null;
    }

    @Override public ItemStack getWeaponItem() { return kit; }
    @Override public Vec3 getSourcePosition() { return shot.impact.getLocation(); }

    static void explode(ServerLevel level, EmplacementImpactEvent shot, ItemStack kit, float damage) {
        var source = new EmplacementBlast(level, shot, kit, damage);
        level.explode(shot.operator, source, null, source.getSourcePosition(), (float) shot.kind.power(),
                false, source.builder != null ? Level.ExplosionInteraction.TNT : Level.ExplosionInteraction.NONE);
    }

    // Expand the candidate lists before protection listeners filter them. Block power and damage radius are independent.
    static void prepare(ExplosionEvent.Detonate event) {
        var explosion = event.getExplosion();
        if (!(explosion.getDamageSource() instanceof EmplacementBlast blast)) return;
        var level = explosion.level();
        var center = explosion.center();
        double radius = blast.shot.radius;
        var entities = event.getAffectedEntities();
        if (radius > 2 * explosion.radius()) {
            var bounds = new AABB(center, center).inflate(radius);
            var present = new HashSet<>(entities);
            entities.addAll(level.getEntities(blast.shot.operator, bounds, e -> !present.contains(e)));
        }
        if (blast.shot.operator.getBoundingBox().distanceToSqr(center) < radius * radius)
            entities.add(blast.shot.operator);

        var blocks = event.getAffectedBlocks();
        if (blast.builder == null) {
            blocks.clear();
            return;
        }
        blocks.removeIf(pos -> fortification(level.getBlockState(pos)));
        var struck = blast.shot.impact instanceof BlockHitResult block ? block.getBlockPos() : BlockPos.containing(center);
        double reach = blast.shot.kind.fortRadius();
        int size = (int) Math.ceil(reach);
        for (var pos : BlockPos.betweenClosed(struck.offset(-size, -size, -size), struck.offset(size, size, size))) {
            var state = level.getBlockState(pos);
            if (!fortification(state)) continue;
            if (state.is(REINFORCED) && blast.shot.kind == Kind.TYPE89_DISCHARGER) continue;
            double limit = state.is(REINFORCED) || blast.cracks(state) ? Math.min(reach, EmplacementConfig.CRACK_RADIUS.get()) : reach;
            if (pos.equals(struck) || pos.distToCenterSqr(center) <= limit * limit) blocks.add(pos.immutable());
        }
    }

    private static boolean fortification(BlockState state) {
        return state.is(FORTIFICATIONS) || state.is(REINFORCED) || fieldBlock(state);
    }

    private static boolean fieldBlock(BlockState state) {
        if (state.is(Tags.BlockItems.GLASS_BLOCKS.block()) || state.is(Tags.BlockItems.GLASS_PANES.block())) return true;
        var id = state.getBlock().builtInRegistryHolder().key().identifier();
        return id.getNamespace().equals("beatjap") && FIELD_BLOCKS.contains(id.getPath());
    }

    private boolean cracks(BlockState state) {
        if (state.is(REINFORCED)) return shot.kind != Kind.TYPE96_150MM_HOWITZER && shot.kind != Kind.SFH18;
        return shot.kind == Kind.TYPE89_DISCHARGER && state.is(FORTIFICATIONS) && !fieldBlock(state);
    }

    static void resolve(ExplosionEvent.Detonate event) {
        var explosion = event.getExplosion();
        if (!(explosion.getDamageSource() instanceof EmplacementBlast blast)) return;
        NeoForge.EVENT_BUS.post(blast.shot);
        var entities = event.getAffectedEntities();
        for (var target : new HashSet<>(entities)) blast.hurt(explosion, target);
        // Leave only terrain for the vanilla pass, after sampling cover.
        entities.clear();
        if (blast.builder != null) event.getAffectedBlocks().removeIf(pos -> !blast.breakable(explosion, pos));
        else event.getAffectedBlocks().clear();
    }

    private void hurt(ServerExplosion explosion, Entity target) {
        if (target.isSpectator() || target.ignoreExplosion(explosion)
                || shot.operator instanceof Player player && target instanceof Player other
                && other != player && !player.canHarmPlayer(other)) return;
        var center = explosion.center();
        var level = explosion.level();
        float amount = damage;
        if (!(shot.impact instanceof EntityHitResult hit && hit.getEntity() == target)) {
            double distance = Math.sqrt(target.getBoundingBox().distanceToSqr(center));
            if (distance >= shot.radius) return;
            var start = shot.impact instanceof BlockHitResult block ? center.relative(block.getDirection(), .001) : center;
            int visible = visible(level, start, target.getEyePosition(), target)
                    + visible(level, start, target.getBoundingBox().getCenter(), target);
            amount *= (1 - distance / shot.radius) * visible / 2;
        }
        if (amount > 0) target.hurtServer(level, this, amount);
    }

    private static int visible(ServerLevel level, Vec3 center, Vec3 point, Entity target) {
        var ray = new ClipContext(center, point, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, target);
        return level.clip(ray).getType() == HitResult.Type.MISS ? 1 : 0;
    }

    private boolean breakable(ServerExplosion explosion, BlockPos pos) {
        var level = explosion.level();
        if (!level.isLoaded(pos) || !level.mayInteract(builder, pos)
                || !builder.mayInteract(level, pos)) return false;
        var state = level.getBlockState(pos);
        if (state.isAir() || state.getDestroySpeed(level, pos) < 0 || state.getExplosionResistance(level, pos, explosion) >= 1200
                || state.is(Tags.BlockItems.CHESTS.block()) || state.is(Tags.BlockItems.BARRELS.block()) || state.is(BlockTags.SHULKER_BOXES)
                || state.getBlock().builtInRegistryHolder().key().identifier().equals(AMMO_CRATE)
                || !EventHooks.onEntityDestroyBlock(builder, pos, state)) return false;
        if (!cracks(state)) return true;
        var cracked = BlockStateProperties.CRACKED;
        if (!state.hasProperty(cracked)) return false;
        if (state.getValue(cracked)) return true;
        level.setBlockAndUpdate(pos, state.setValue(cracked, true));
        return false;
    }
}
