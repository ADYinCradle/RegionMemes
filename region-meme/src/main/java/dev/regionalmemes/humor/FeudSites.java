package dev.regionalmemes.humor;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.UUID;
import java.util.function.Predicate;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.GlobalPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.ai.village.poi.PoiTypes;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.npc.villager.VillagerProfession;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BedPart;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;

final class FeudSites {
    static final Identifier SUBEI = Humor.id("subei");
    static final Identifier HEBEI = Humor.id("hebei");
    static final Identifier BEIJING = Humor.id("beijing");
    static final int CAPITAL_RADIUS = 48;
    private static final List<Direction> CARDINAL = List.of(Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST);

    static void register() {
        Decoration.registerSpecial(Humor.id("subei_quarter"), json -> {
            var template = json.id("template");
            return (level, village, rule) -> quarter(level, village, rule, template);
        });
        Decoration.registerSpecial(Humor.id("capital_checkpoint"), json -> {
            var template = json.id("template");
            var roads = Meme.blocks(json, "roads");
            return (level, village, rule) -> checkpoint(level, village, rule, template, roads);
        });
        Decoration.registerSpecial(Humor.id("mango_gardens"), json -> {
            var roads = Meme.blocks(json, "roads");
            return (level, village, rule) -> gardens(level, village, rule, roads);
        });
    }

    static CompoundTag site(Village village, Identifier rule) { return village.state(rule.withPrefix("site/")); }

    private static void save(Village village, Identifier rule, CompoundTag data) {
        village.setState(rule.withPrefix("site/"), data);
    }

    private static boolean quarter(ServerLevel level, Village village, Identifier rule, Identifier templateId) {
        if (level.getGameTime() % 100 != 0) return false;
        int x = village.center().getX() - 13;
        int z = village.bounds().minZ() - 23;
        var middle = surface(level, x + 13, z + 10);
        if (middle == null) return false;
        var homes = new ArrayList<BlockPos>();
        var lots = List.of(new BlockPos(3, 0, 5), new BlockPos(8, 0, 4), new BlockPos(16, 0, 5),
                new BlockPos(21, 0, 6), new BlockPos(2, 0, 11), new BlockPos(7, 0, 12), new BlockPos(11, 0, 11),
                new BlockPos(17, 0, 11), new BlockPos(23, 0, 9), new BlockPos(3, 0, 19), new BlockPos(9, 0, 19),
                new BlockPos(16, 0, 19), new BlockPos(23, 0, 19));
        var origin = new BlockPos(x, middle.getY(), z);
        var template = template(level, templateId);
        if (template != null && placeSurfaceTemplate(level, template, origin, Rotation.NONE, false)) {
            for (var lot : lots) {
                var home = origin.offset(lot).above();
                if (standing(level, home)) homes.add(home);
            }
        } else {
            var pads = new ArrayList<BlockPos>();
            for (int row = 0; row < 3; row++) {
                for (int column = 0; column < 4; column++) {
                    var ground = surface(level, x + 2 + 6 * column, z + 2 + 6 * row);
                    if (ground == null || !loadedBox(level, box(ground.offset(-1, 0, -1), 4, 4, 4))) return false;
                    pads.add(ground);
                }
            }
            for (var pad : pads) {
                var corner = pad.offset(-1, 0, -1);
                if (!surfaceLot(level, box(corner, 4, 4, 4), false)) continue;
                for (var pos : BlockPos.betweenClosed(corner, corner.offset(3, 3, 3))) {
                    int dx = pos.getX() - corner.getX();
                    int dy = pos.getY() - corner.getY();
                    int dz = pos.getZ() - corner.getZ();
                    boolean wall = dx == 0 || dx == 3 || dz == 0 || dz == 3;
                    boolean entry = dx == 1 && dz == 3;
                    if (dy == 0) put(level, pos, Blocks.PACKED_MUD);
                    else if (dy == 3) put(level, pos, Blocks.BAMBOO_MOSAIC_SLAB);
                    else if (wall && !entry) put(level, pos, dy == 1 ? Blocks.MUD_BRICKS : Blocks.BAMBOO_MOSAIC);
                    else if (!level.isEmptyBlock(pos)) put(level, pos, Blocks.AIR);
                }
                homes.add(pad.above());
            }
        }
        if (homes.isEmpty()) return false;
        var jobs = List.of(VillagerProfession.LEATHERWORKER, VillagerProfession.SHEPHERD, VillagerProfession.CLERIC);
        for (int i = 0; i < homes.size(); i++) {
            var villager = spawn(level, homes.get(i), SUBEI, true);
            if (villager == null) continue;
            int job = i % jobs.size();
            villager.setVillagerData(villager.getVillagerData().withProfession(level.registryAccess(), jobs.get(job)));
            villager.setVillagerXp(1);
            villager.setCustomName(Component.translatable("meme.regional_memes.r24.job." + (job + 1)));
            setHome(level, villager, homes.get(i));
        }
        var state = new CompoundTag();
        state.putLong("return", homes.getFirst().asLong());
        save(village, rule, state);
        return true;
    }

    private static boolean checkpoint(ServerLevel level, Village village, Identifier rule, Identifier templateId,
            Predicate<BlockState> roads) {
        if (level.getGameTime() % 100 != 0) return false;
        var hebei = Villages.get(level).nearest(village, HEBEI, CAPITAL_RADIUS).orElse(null);
        if (hebei == null) return false;
        var center = village.center();
        int dx = hebei.center().getX() - center.getX();
        int dz = hebei.center().getZ() - center.getZ();
        var direction = Math.abs(dx) > Math.abs(dz) ? (dx < 0 ? Direction.WEST : Direction.EAST)
                : (dz < 0 ? Direction.NORTH : Direction.SOUTH);
        var flank = direction.getClockWise();
        var bounds = village.bounds();
        int edgeX = direction == Direction.WEST ? bounds.minX() : direction == Direction.EAST ? bounds.maxX() : center.getX();
        int edgeZ = direction == Direction.NORTH ? bounds.minZ() : direction == Direction.SOUTH ? bounds.maxZ() : center.getZ();
        var edge = new BlockPos(edgeX, center.getY(), edgeZ);
        var road = BlockPos.betweenClosedStream(edge.offset(-10, 0, -10), edge.offset(10, 0, 10))
                .map(pos -> surface(level, pos.getX(), pos.getZ())).filter(pos -> pos != null && roads.test(level.getBlockState(pos)))
                .min(Comparator.comparingDouble(pos -> pos.atY(edge.getY()).distSqr(edge)));
        var anchor = road.orElse(edge.relative(direction, 3));
        var template = template(level, templateId);
        for (int shift : new int[] {0, 4, 8, -4}) {
            var at = anchor.relative(direction, shift);
            var floor = surface(level, at.getX(), at.getZ());
            if (floor == null) continue;
            var rotation = switch (direction) {
                case SOUTH -> Rotation.CLOCKWISE_180;
                case EAST -> Rotation.CLOCKWISE_90;
                case WEST -> Rotation.COUNTERCLOCKWISE_90;
                default -> Rotation.NONE;
            };
            boolean placed = false;
            if (template != null) {
                var size = template.getSize(rotation);
                var corner = floor.offset(-size.getX() / 2, 0, -size.getZ() / 2);
                placed = placeSurfaceTemplate(level, template, corner, rotation, true);
            }
            if (!placed && !checkpointFallback(level, floor, direction, flank)) continue;
            var booth = floor.relative(flank, 3).above();
            if (level.getBlockState(booth).is(Blocks.SNOW)) put(level, booth, Blocks.AIR);
            var entrance = BlockPos.betweenClosedStream(booth.offset(-2, -1, -2), booth.offset(2, 1, 2))
                    .filter(pos -> standing(level, pos)).map(BlockPos::immutable)
                    .min(Comparator.comparingDouble(booth::distSqr)).orElse(floor.above());
            var guard = spawn(level, entrance, BEIJING, false);
            var state = new CompoundTag();
            state.putLong("checkpoint", floor.above().asLong());
            state.putInt("direction_x", direction.getStepX());
            state.putInt("direction_z", direction.getStepZ());
            if (guard != null) {
                guard.setHomeTo(floor.above(), 8);
                guard.setCustomName(Component.translatable("meme.regional_memes.r27.guard"));
                state.putString("guard", guard.getStringUUID());
            }
            save(village, rule, state);
            return true;
        }
        return false;
    }

    private static boolean checkpointFallback(ServerLevel level, BlockPos floor, Direction road, Direction flank) {
        var booth = floor.relative(flank, 2);
        var footprint = BoundingBox.fromCorners(floor.relative(flank.getOpposite(), 2).relative(road.getOpposite(), 2),
                booth.relative(flank, 2).relative(road, 2).above(3));
        if (!surfaceLot(level, footprint, true)) return false;
        for (int x = -1; x <= 1; x++) {
            for (int z = -2; z <= 2; z++) put(level, floor.relative(flank, x).relative(road, z), Blocks.GRAVEL);
        }
        put(level, floor.relative(flank.getOpposite(), 2).above(), Blocks.COBBLESTONE_WALL);
        for (int x = 0; x <= 2; x++) {
            for (int z = -1; z <= 1; z++) {
                var base = booth.relative(flank, x).relative(road, z);
                put(level, base, Blocks.COBBLESTONE);
                put(level, base.above(3), Blocks.SPRUCE_SLAB);
                if (x == 2 || z != 0 && x == 0) put(level, base.above(), Blocks.OAK_FENCE);
                if (x == 2) put(level, base.above(2), Blocks.OAK_PLANKS);
            }
        }
        return true;
    }

    static Villager guard(ServerLevel level, CompoundTag site) {
        String id = site.getStringOr("guard", "");
        return !id.isEmpty() && level.getEntity(UUID.fromString(id)) instanceof Villager villager && villager.isAlive()
                ? villager : null;
    }

    private static boolean gardens(ServerLevel level, Village village, Identifier rule, Predicate<BlockState> roads) {
        if (level.getGameTime() % 100 != 0) return false;
        var center = village.center();
        var bounds = village.bounds();
        var ground = BlockPos.betweenClosedStream(center.offset(-24, 0, -24), center.offset(24, 0, 24))
                .filter(pos -> bounds.isInside(pos))
                .map(pos -> surface(level, pos.getX(), pos.getZ())).filter(pos -> pos != null && roads.test(level.getBlockState(pos)))
                .sorted(Comparator.comparingDouble(center::distSqr)).toList();
        var fruit = new ArrayList<BlockPos>();
        var trees = new ArrayList<BlockPos>();
        for (var path : ground) {
            if (trees.size() >= 3) break;
            for (var side : CARDINAL) {
                var plot = path.relative(side, 3);
                var base = surface(level, plot.getX(), plot.getZ());
                if (base == null || !village.contains(base, 0)) continue;
                var soil = level.getBlockState(base);
                if (!soil.is(BlockTags.DIRT) && !soil.is(Blocks.GRASS_BLOCK)) continue;
                if (trees.stream().anyMatch(tree -> tree.distSqr(base) < 64)
                        || !surfaceLot(level, box(base.offset(-2, 0, -2), 5, 6, 5), false)) continue;
                plantTree(level, base, side, fruit);
                trees.add(base);
                break;
            }
        }
        if (fruit.isEmpty()) return false;
        var state = new CompoundTag();
        state.putLongArray("fruit", fruit.stream().mapToLong(BlockPos::asLong).toArray());
        save(village, rule, state);
        return true;
    }

    private static void plantTree(ServerLevel level, BlockPos base, Direction side, List<BlockPos> fruit) {
        for (int y = 1; y <= 4; y++) put(level, base.above(y), Blocks.JUNGLE_LOG);
        var leaf = HumorItems.MANGO_LEAVES.get().defaultBlockState().setValue(LeavesBlock.PERSISTENT, true);
        var ripe = HumorItems.MANGO_FRUIT_LEAVES.get().defaultBlockState().setValue(LeavesBlock.PERSISTENT, true);
        for (int y = 3; y <= 5; y++) {
            int radius = y == 4 ? 2 : 1;
            for (int x = -radius; x <= radius; x++) {
                for (int z = -radius; z <= radius; z++) {
                    if (Math.abs(x) + Math.abs(z) > radius + 1 || y < 5 && x == 0 && z == 0) continue;
                    var pos = base.offset(x, y, z);
                    boolean hangsFruit = y == 3 && (x == side.getStepX() && z == side.getStepZ()
                            || x == -side.getStepX() && z == -side.getStepZ());
                    level.setBlock(pos, hangsFruit ? ripe : leaf, Block.UPDATE_ALL);
                    if (hangsFruit) fruit.add(pos);
                }
            }
        }
    }

    static boolean tomb(ServerLevel level, BlockPos opening, Identifier templateId) {
        var template = template(level, templateId);
        if (template != null) {
            var origin = opening.offset(-5, -7, -12);
            var settings = settings(Rotation.NONE);
            var bounds = template.getBoundingBox(settings, origin);
            if (bounds.isInside(opening) && underground(level, bounds, opening)
                    && template.placeInWorld(level, origin, origin, settings, level.getRandom(), Block.UPDATE_CLIENTS)) {
                put(level, opening, Blocks.AIR);
                fillTombChest(level, origin.offset(5, 2, 2));
                return true;
            }
        }
        var origin = opening.offset(-2, -4, -2);
        var bounds = box(origin, 5, 5, 5);
        if (!underground(level, bounds, opening)) return false;
        for (var pos : BlockPos.betweenClosed(origin, origin.offset(4, 4, 4))) {
            int x = pos.getX() - origin.getX();
            int y = pos.getY() - origin.getY();
            int z = pos.getZ() - origin.getZ();
            boolean wall = x == 0 || x == 4 || y == 0 || y == 4 || z == 0 || z == 4;
            put(level, pos, !wall || pos.equals(opening) ? Blocks.AIR : Blocks.TUFF_BRICKS);
        }
        for (int y = 1; y <= 3; y++) put(level, origin.offset(2, y, 2), Blocks.SCAFFOLDING);
        var chest = origin.offset(2, 1, 1);
        put(level, chest, Blocks.CHEST);
        fillTombChest(level, chest);
        return true;
    }

    private static void fillTombChest(ServerLevel level, BlockPos pos) {
        if (level.getBlockEntity(pos) instanceof ChestBlockEntity chest && chest.isEmpty()) {
            chest.setItem(0, HumorItems.QIN_BRICK.toStack());
            chest.setItem(4, HumorItems.POTTERY_JAR.get().asItem().getDefaultInstance());
        }
    }

    private static boolean underground(ServerLevel level, BoundingBox bounds, BlockPos opening) {
        return loadedBox(level, bounds) && BlockPos.betweenClosedStream(bounds).allMatch(pos -> {
            var state = level.getBlockState(pos);
            return pos.equals(opening) && state.isAir() || state.getFluidState().isEmpty() && !state.hasBlockEntity() && natural(state);
        });
    }

    private static StructureTemplate template(ServerLevel level, Identifier id) {
        return level.getStructureTemplateManager().get(id).orElse(null);
    }

    private static StructurePlaceSettings settings(Rotation rotation) {
        return new StructurePlaceSettings().setRotation(rotation).setIgnoreEntities(true).setKnownShape(true);
    }

    private static boolean placeSurfaceTemplate(ServerLevel level, StructureTemplate template, BlockPos corner,
            Rotation rotation, boolean road) {
        var settings = settings(rotation);
        var relative = template.getBoundingBox(settings, BlockPos.ZERO);
        var origin = corner.offset(-relative.minX(), -relative.minY(), -relative.minZ());
        var bounds = template.getBoundingBox(settings, origin);
        return surfaceLot(level, bounds, road)
                && template.placeInWorld(level, origin, origin, settings, level.getRandom(), Block.UPDATE_CLIENTS);
    }

    private static boolean surfaceLot(ServerLevel level, BoundingBox bounds, boolean road) {
        return loadedBox(level, bounds.inflatedBy(1)) && BlockPos.betweenClosedStream(bounds).allMatch(pos -> {
            var state = level.getBlockState(pos);
            if (!state.getFluidState().isEmpty() || state.hasBlockEntity()) return false;
            if (pos.getY() == bounds.minY()) {
                var below = level.getBlockState(pos.below());
                return (natural(state) || state.is(Blocks.GRASS_BLOCK) || road && state.is(Blocks.DIRT_PATH)
                        || state.isAir() && natural(below))
                        && !below.isAir() && below.getFluidState().isEmpty();
            }
            return state.canBeReplaced() && !state.is(BlockTags.LEAVES);
        });
    }

    static BlockPos surface(ServerLevel level, int x, int z) {
        var column = new BlockPos(x, level.getMinY(), z);
        if (!Decoration.loaded(level, column)) return null;
        return column.atY(level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z) - 1);
    }

    static boolean standing(ServerLevel level, BlockPos pos) {
        return Decoration.loaded(level, pos.above()) && level.isEmptyBlock(pos) && level.isEmptyBlock(pos.above())
                && level.getBlockState(pos.below()).isFaceSturdy(level, pos.below(), Direction.UP);
    }

    static BoundingBox box(BlockPos min, int x, int y, int z) {
        return BoundingBox.fromCorners(min, min.offset(x - 1, y - 1, z - 1));
    }

    private static boolean loadedBox(ServerLevel level, BoundingBox bounds) {
        return bounds.minY() >= level.getMinY() && bounds.maxY() < level.getMaxY()
                && bounds.intersectingChunks().allMatch(chunk -> Decoration.loaded(level, chunk));
    }

    private static boolean natural(BlockState state) {
        return state.is(BlockTags.DIRT) || state.is(BlockTags.BASE_STONE_OVERWORLD) || state.is(Blocks.SAND)
                || state.is(Blocks.RED_SAND) || state.is(Blocks.GRAVEL);
    }

    private static void put(ServerLevel level, BlockPos pos, Block block) {
        level.setBlock(pos, block.defaultBlockState(), Block.UPDATE_ALL);
    }

    private static Villager spawn(ServerLevel level, BlockPos pos, Identifier region, boolean migrant) {
        if (!standing(level, pos)) return null;
        var villager = EntityTypes.VILLAGER.spawn(level, pos, EntitySpawnReason.COMMAND);
        if (villager != null) {
            Humor.setOrigin(villager, new Humor.Origin(region, migrant));
            villager.getBrain().eraseMemory(MemoryModuleType.WALK_TARGET);
        }
        return villager;
    }

    private static void setHome(ServerLevel level, Villager villager, BlockPos hut) {
        villager.setHomeTo(hut, 16);
        for (var offset : BlockPos.betweenClosed(hut.offset(-2, 0, -2), hut.offset(2, 0, 2))) {
            var foot = offset.immutable();
            if (foot.equals(hut) || !standing(level, foot) || level.isEmptyBlock(foot.above(2))) continue;
            for (var facing : CARDINAL) {
                var head = foot.relative(facing);
                if (head.equals(hut) || !standing(level, head) || level.isEmptyBlock(head.above(2))) continue;
                var bed = Blocks.BED.brown().defaultBlockState().setValue(BlockStateProperties.HORIZONTAL_FACING, facing);
                level.setBlock(foot, bed.setValue(BlockStateProperties.BED_PART, BedPart.FOOT), Block.UPDATE_CLIENTS);
                level.setBlock(head, bed.setValue(BlockStateProperties.BED_PART, BedPart.HEAD), Block.UPDATE_ALL);
                level.getPoiManager().take(poi -> poi.is(PoiTypes.HOME), (poi, pos) -> pos.equals(head), head, 1)
                        .ifPresent(pos -> villager.getBrain().setMemory(MemoryModuleType.HOME, GlobalPos.of(level.dimension(), pos)));
                return;
            }
        }
    }

    private FeudSites() {}
}
