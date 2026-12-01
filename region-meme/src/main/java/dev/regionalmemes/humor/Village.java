package dev.regionalmemes.humor;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.levelgen.structure.BoundingBox;

public final class Village {
    public record Id(Identifier structure, ChunkPos start) {
        static final Codec<Id> CODEC = RecordCodecBuilder.create(i -> i.group(
                Identifier.CODEC.fieldOf("structure").forGetter(Id::structure),
                ChunkPos.CODEC.fieldOf("start").forGetter(Id::start)
        ).apply(i, Id::new));
    }

    static final Codec<Village> CODEC = RecordCodecBuilder.create(i -> i.group(
            Id.CODEC.fieldOf("id").forGetter(Village::id),
            BoundingBox.CODEC.fieldOf("bounds").forGetter(v -> v.bounds),
            Identifier.CODEC.fieldOf("region").forGetter(Village::region),
            Region.Tier.CODEC.fieldOf("tier").forGetter(Village::tier),
            Codec.STRING.fieldOf("name").forGetter(v -> v.name),
            Codec.LONG.fieldOf("registered_at").forGetter(Village::registeredAt),
            Codec.unboundedMap(Identifier.CODEC, CompoundTag.CODEC)
                    .optionalFieldOf("state", Map.of()).forGetter(v -> v.state)
    ).apply(i, Village::new));

    private final Id id;
    private final BoundingBox bounds;
    private Identifier region;
    private final Region.Tier tier;
    private String name;
    private final long registeredAt;
    private final Map<Identifier, CompoundTag> state;
    private Runnable dirty;

    Village(Id id, BoundingBox bounds, Identifier region, Region.Tier tier, String name, long registeredAt,
            Map<Identifier, CompoundTag> state) {
        this.id = id;
        this.bounds = bounds;
        this.region = region;
        this.tier = tier;
        this.name = name;
        this.registeredAt = registeredAt;
        this.state = new HashMap<>(state);
    }

    void onChange(Runnable dirty) { this.dirty = dirty; }

    public Id id() { return id; }
    public Identifier region() { return region; }
    public Region.Tier tier() { return tier; }
    public Component name() { return Component.translatable(name); }
    public long registeredAt() { return registeredAt; }
    public BlockPos center() { return bounds.getCenter(); }
    public BoundingBox bounds() { return bounds.moved(0, 0, 0); }

    public CompoundTag state(Identifier key) {
        var data = state.get(key);
        return data == null ? new CompoundTag() : data.copy();
    }

    public void setState(Identifier key, CompoundTag data) {
        if (data.isEmpty()) state.remove(key);
        else state.put(key, data.copy());
        dirty.run();
    }

    public boolean setRegion(ServerLevel level, Identifier region) {
        return Humor.region(level.registryAccess(), region).map(value -> {
            this.region = region;
            this.name = Villages.name(level, id, region, value);
            dirty.run();
            return true;
        }).orElse(false);
    }

    boolean contains(BlockPos pos, int margin) {
        return bounds.intersects(pos.getX() - margin, pos.getZ() - margin,
                pos.getX() + margin, pos.getZ() + margin);
    }

    double horizontalDistanceSqr(BlockPos pos) {
        double dx = pos.getX() - Math.clamp(pos.getX(), bounds.minX(), bounds.maxX());
        double dz = pos.getZ() - Math.clamp(pos.getZ(), bounds.minZ(), bounds.maxZ());
        return dx * dx + dz * dz;
    }

    Optional<Region> definition(ServerLevel level) {
        return Humor.region(level.registryAccess(), region);
    }
}
