package dev.regionalmemes.humor;

import com.mojang.serialization.Codec;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.QuartPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.chunk.ProtoChunk;
import net.minecraft.world.level.chunk.UpgradeData;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.densityfunction.SamplerContext;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.levelgen.structure.placement.ConcentricRingsStructurePlacement;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;

public final class Villages extends SavedData {
    private static final TagKey<Structure> VILLAGE = TagKey.create(Registries.STRUCTURE, Identifier.withDefaultNamespace("village"));
    static final int NEAR = 20;
    static final int MAX_PROXIMITY = 50;
    private static final Comparator<Village.Id> ID_ORDER = Comparator.comparing(Village.Id::structure)
            .thenComparingInt(id -> id.start().x()).thenComparingInt(id -> id.start().z());
    private static final SavedDataType<Villages> TYPE = new SavedDataType<>(Humor.id("villages"),
            () -> new Villages(List.of()), Village.CODEC.listOf().xmap(Villages::new, Villages::list));

    private final Map<Village.Id, Village> villages = new HashMap<>();
    private final Map<Long, List<Village>> byChunk = new HashMap<>();

    private Villages(List<Village> entries) { entries.forEach(this::add); }

    public static Villages get(ServerLevel level) { return level.getDataStorage().computeIfAbsent(TYPE); }

    public List<Village> list() {
        return villages.values().stream().sorted(Comparator.comparing(Village::id, ID_ORDER)).toList();
    }

    Optional<Village> at(BlockPos pos, int margin) {
        return at(pos, margin, village -> true);
    }

    Optional<Village> at(BlockPos pos, int margin, java.util.function.Predicate<Village> filter) {
        return byChunk.getOrDefault(ChunkPos.containing(pos).pack(), List.of()).stream()
                .filter(village -> village.contains(pos, margin) && filter.test(village))
                .min(Comparator.comparingDouble((Village v) -> v.center().distSqr(pos)).thenComparing(Village::id, ID_ORDER));
    }

    Optional<Village> nearest(Village source, Identifier region, int chunks) {
        var start = source.id().start();
        return villages.values().stream().filter(village -> village.region().equals(region)
                        && !village.id().equals(source.id()) && start.distanceSquared(village.id().start()) <= chunks * chunks)
                .min(Comparator.comparingInt((Village v) -> start.distanceSquared(v.id().start())).thenComparing(Village::id, ID_ORDER));
    }

    private void add(Village village) {
        villages.put(village.id(), village);
        village.onChange(this::setDirty);
        village.bounds().inflatedBy(MAX_PROXIMITY, 0, MAX_PROXIMITY).intersectingChunks().forEach(chunk ->
                byChunk.computeIfAbsent(chunk.pack(), key -> new ArrayList<>()).add(village));
    }

    Optional<Village> discover(ServerLevel level, BlockPos pos) {
        return discover(level, pos, NEAR);
    }

    Optional<Village> discover(ServerLevel level, BlockPos pos, int margin) {
        // Structure references point to actual starts. Both the reference and start chunk must be loaded.
        Set<Village.Id> seen = new HashSet<>();
        int radius = margin > NEAR ? (margin + 15) / 16 : 2;
        ChunkPos.rangeClosed(ChunkPos.containing(pos), radius).forEach(chunk -> {
            var loaded = level.getChunkSource().getChunkNow(chunk.x(), chunk.z());
            if (loaded == null) return;
            loaded.getAllReferences().forEach((structure, starts) -> structureId(level, structure).ifPresent(id -> {
                for (long packed : starts) {
                    var start = ChunkPos.unpack(packed);
                    if (!seen.add(new Village.Id(id, start))) continue;
                    var origin = level.getChunkSource().getChunkNow(start.x(), start.z());
                    if (origin == null) continue;
                    var entry = origin.getStartForStructure(structure);
                    if (entry != null && entry.isValid() && near(entry.getBoundingBox(), pos, margin)) register(level, entry);
                }
            }));
            loaded.getAllStarts().values().forEach(entry -> {
                if (entry.isValid() && near(entry.getBoundingBox(), pos, margin)) register(level, entry);
            });
        });
        return at(pos, margin);
    }

    private static boolean near(BoundingBox box, BlockPos pos, int margin) {
        return box.intersects(pos.getX() - margin, pos.getZ() - margin, pos.getX() + margin, pos.getZ() + margin);
    }

    private Optional<Village> register(ServerLevel level, StructureStart start) {
        return structureId(level, start.getStructure()).flatMap(id ->
                register(level, new Village.Id(id, start.getChunkPos()), start.getBoundingBox()));
    }

    private static Optional<Identifier> structureId(ServerLevel level, Structure structure) {
        var holder = level.registryAccess().lookupOrThrow(Registries.STRUCTURE).wrapAsHolder(structure);
        return holder.is(VILLAGE) ? holder.unwrapKey().map(key -> key.identifier()) : Optional.empty();
    }

    public Optional<Village> register(ServerLevel level, Village.Id id, BoundingBox bounds) {
        var existing = villages.get(id);
        if (existing != null) return Optional.of(existing);
        var tier = HumorData.tier(id.structure());
        return assign(level, id).flatMap(region -> Humor.region(level.registryAccess(), region).map(definition -> {
            var village = new Village(id, bounds.moved(0, 0, 0), region, tier, name(level, id, region, definition),
                    level.getGameTime(), Map.of());
            add(village);
            setDirty();
            return village;
        }));
    }

    public static Optional<Identifier> assign(ServerLevel level, Village.Id id) {
        var regions = Humor.regions(level.registryAccess());
        var base = baseRegion(level, regions, id);
        if (base.isEmpty() || !level.structureManager().shouldGenerateStructures()) return base;
        if (Humor.region(level.registryAccess(), base.orElseThrow()).orElseThrow().neighbors().stream()
                .anyMatch(neighbor -> neighbor.meme().map(Humor::enabled).orElse(true))) return base;

        int radius = regions.stream().flatMap(region -> region.value().neighbors().stream())
                .filter(neighbor -> neighbor.meme().map(Humor::enabled).orElse(true))
                .mapToInt(Region.Neighbor::chunks).max().orElse(0);
        if (radius == 0) return base;
        var candidates = matching(regions, biome(level, id.start()), HumorData.tier(id.structure()));
        if (candidates.isEmpty()) return base;
        var eligible = candidates.stream().map(holder -> holder.key().identifier()).collect(java.util.stream.Collectors.toSet());

        record Preference(Identifier region, Village.Id origin, int distance) {}
        var preferences = new ArrayList<Preference>();
        for (var chunk : nearbyStarts(level, id.start(), radius)) {
            var scratch = new ProtoChunk(chunk, UpgradeData.EMPTY, level, level.palettedContainerFactory(), null);
            var cache = level.getChunkSource();
            cache.getGenerator().createStructures(level.registryAccess(), cache.getGeneratorState(),
                    level.structureManager(), scratch, level.getStructureTemplateManager(), level.dimension());
            int distance = chunk.distanceSquared(id.start());
            for (var structure : scratch.getAllStarts().keySet()) {
                structureId(level, structure).ifPresent(structureKey -> {
                    var origin = new Village.Id(structureKey, chunk);
                    if (id.equals(origin)) return;
                    baseRegion(level, regions, origin).flatMap(key -> Humor.region(level.registryAccess(), key)).ifPresent(region -> {
                        for (var neighbor : region.neighbors()) {
                            if (distance <= neighbor.chunks() * neighbor.chunks() && eligible.contains(neighbor.region())
                                    && neighbor.meme().map(Humor::enabled).orElse(true)) {
                                preferences.add(new Preference(neighbor.region(), origin, distance));
                            }
                        }
                    });
                });
            }
        }
        return preferences.stream().min(Comparator.comparingInt(Preference::distance)
                .thenComparing(Preference::origin, ID_ORDER).thenComparing(Preference::region))
                .map(Preference::region).or(() -> base);
    }

    private static Set<ChunkPos> nearbyStarts(ServerLevel level, ChunkPos center, int radius) {
        var state = level.getChunkSource().getGeneratorState();
        var result = new HashSet<ChunkPos>();
        for (var holder : state.possibleStructureSets()) {
            var set = holder.value();
            if (set.structures().stream().noneMatch(entry -> entry.structure().is(VILLAGE))) continue;
            switch (set.placement()) {
                case RandomSpreadStructurePlacement spread -> {
                    int spacing = spread.spacing();
                    int minX = Math.floorDiv(center.x() - radius, spacing);
                    int maxX = Math.floorDiv(center.x() + radius, spacing);
                    int minZ = Math.floorDiv(center.z() - radius, spacing);
                    int maxZ = Math.floorDiv(center.z() + radius, spacing);
                    for (int x = minX; x <= maxX; x++) {
                        for (int z = minZ; z <= maxZ; z++) {
                            result.add(spread.getPotentialStructureChunk(state.getLevelSeed(), x * spacing, z * spacing));
                        }
                    }
                }
                case ConcentricRingsStructurePlacement ring -> {
                    var positions = state.getRingPositionsFor(ring);
                    if (positions != null) result.addAll(positions);
                }
                default -> ChunkPos.rangeClosed(center, radius).filter(chunk ->
                        set.placement().isStructureChunk(state, chunk.x(), chunk.z())).forEach(result::add);
            }
        }
        result.removeIf(chunk -> chunk.distanceSquared(center) > radius * radius);
        return result;
    }

    private static Optional<Identifier> baseRegion(ServerLevel level, List<Holder.Reference<Region>> regions, Village.Id id) {
        if (regions.isEmpty()) return Optional.empty();
        var biome = biome(level, id.start());
        var tier = HumorData.tier(id.structure());
        var candidates = matching(regions, biome, tier);
        if (candidates.isEmpty()) {
            regions = regions.stream().filter(region -> !region.value().placement().requireBiome()
                    || region.value().placement().matchesBiome(biome)).toList();
            if (regions.isEmpty()) return Optional.empty();
            candidates = regions.stream().filter(region -> {
                var tiers = region.value().placement().tiers();
                return tiers.isEmpty() || tiers.contains(tier);
            }).toList();
        }
        if (candidates.isEmpty()) candidates = regions;
        int weight = candidates.stream().mapToInt(region -> region.value().placement().weight()).sum();
        int roll = random(level, id, 0).nextInt(weight);
        for (var region : candidates) {
            roll -= region.value().placement().weight();
            if (roll < 0) return Optional.of(region.key().identifier());
        }
        throw new IllegalStateException("Invalid region weights");
    }

    private static List<Holder.Reference<Region>> matching(List<Holder.Reference<Region>> regions, Holder<Biome> biome, Region.Tier tier) {
        return regions.stream().filter(region -> region.value().placement().matches(biome, tier)).toList();
    }

    private static Holder<Biome> biome(ServerLevel level, ChunkPos chunk) {
        var cache = level.getChunkSource();
        var state = cache.getGeneratorState().randomState();
        var generator = cache.getGenerator();
        int x = chunk.getMiddleBlockX();
        int z = chunk.getMiddleBlockZ();
        int y = generator.getBaseHeight(x, z, Heightmap.Types.WORLD_SURFACE_WG, level, state);
        var sampler = state.createClimateSampler(SamplerContext.builder().enableCaches().build());
        return generator.getBiomeSource().createResolver(sampler)
                .getNoiseBiome(QuartPos.fromBlock(x), QuartPos.fromBlock(y), QuartPos.fromBlock(z));
    }

    static String name(ServerLevel level, Village.Id id, Identifier region, Region value) {
        return value.villageNames().get(random(level, id, region.hashCode()).nextInt(value.villageNames().size()));
    }

    static RandomSource random(ServerLevel level, Village.Id id, long salt) {
        return RandomSource.create(level.getSeed() ^ Long.rotateLeft(id.start().pack() * 0x9E3779B97F4A7C15L, 27)
                ^ id.structure().hashCode() * 0xD1B54A32D192ED03L ^ level.dimension().identifier().hashCode() ^ salt);
    }
}
