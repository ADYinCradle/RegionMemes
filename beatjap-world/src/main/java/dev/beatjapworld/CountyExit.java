package dev.beatjapworld;

import java.util.Locale;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.WorldGenRegion;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.RandomSource;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.WallBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.SlabType;
import net.minecraft.world.level.block.state.properties.WallSide;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.TerrainAdjustment;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceSerializationContext;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceType;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.common.world.PieceBeardifierModifier;

final class CountyExit extends StructurePiece implements PieceBeardifierModifier {
    static final StructurePieceType TYPE = CountyExit::new;
    private static final Identifier APPROACH = Identifier.fromNamespaceAndPath(BeatjapWorld.MOD_ID, "county/approach");
    private static final int MAX_PILE = 32;
    private static final int UPDATE = Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE;
    private static final BlockState WATER = Blocks.WATER.defaultBlockState();
    private final BlockPos origin;
    private final Rotation turn;
    private final boolean candidate;

    enum Plan implements StringRepresentable {
        STREET, ROAD, FORWARD, LOW_X, HIGH_X, PLATFORM;

        @Override
        public String getSerializedName() {
            return name().toLowerCase(Locale.ROOT);
        }
    }

    static final AttachmentType<Plan> PLAN = AttachmentType.builder(() -> Plan.PLATFORM)
            .serialize(StringRepresentable.fromEnum(Plan::values).fieldOf("plan")).build();

    CountyExit(BlockPos origin, Rotation turn, boolean candidate) {
        super(TYPE, 0, BoundingBox.fromCorners(origin.below(MAX_PILE), origin.offset(new BlockPos(13, 6, 12).rotate(turn))));
        this.origin = origin;
        this.turn = turn;
        this.candidate = candidate;
    }

    private CountyExit(StructurePieceSerializationContext context, CompoundTag tag) {
        super(TYPE, tag);
        origin = tag.read("origin", BlockPos.CODEC).orElseThrow();
        turn = tag.read("turn", Rotation.CODEC).orElseThrow();
        candidate = tag.getBooleanOr("candidate", false);
    }

    @Override
    protected void addAdditionalSaveData(StructurePieceSerializationContext context, CompoundTag tag) {
        tag.store("origin", BlockPos.CODEC, origin);
        tag.store("turn", Rotation.CODEC, turn);
        tag.putBoolean("candidate", candidate);
    }

    @Override public TerrainAdjustment getTerrainAdjustment() { return TerrainAdjustment.NONE; }
    @Override public BoundingBox getBeardifierBox() { return boundingBox; }
    @Override @SuppressWarnings("removal") public int getGroundLevelDelta() { return 0; }

    private BlockPos at(int x, int z) {
        return origin.offset(new BlockPos(x, 0, z).rotate(turn));
    }

    @Override
    public void postProcess(WorldGenLevel level, StructureManager manager, ChunkGenerator generator, RandomSource random,
            BoundingBox clip, ChunkPos chunk, BlockPos reference) {
        if (!(level instanceof WorldGenRegion region)) return;
        // Each gate occupies at most 2x2 chunks, all within the FEATURES terrain window.
        // Persist the first decision in each participating chunk, including a rejected street.
        var parts = boundingBox.intersectingChunks().map(c -> region.getChunk(c.x(), c.z())).toList();
        var plan = parts.stream().filter(c -> c.hasData(PLAN)).map(c -> c.getData(PLAN)).findFirst()
                .orElseGet(() -> choose(region, candidate && parts.stream()
                        .noneMatch(c -> c.getPersistedStatus().isOrAfter(ChunkStatus.FEATURES))));
        region.getChunk(chunk.x(), chunk.z()).setData(PLAN, plan);
        if (plan == Plan.STREET) {
            var settings = new StructurePlaceSettings().setRotation(turn).setBoundingBox(clip).setKnownShape(true);
            region.getLevel().getStructureTemplateManager().get(APPROACH).orElseThrow()
                    .placeInWorld(region, origin, reference, settings, random, UPDATE);
        } else if (plan == Plan.ROAD) {
            for (int x = 5; x <= 8; x++) {
                var p = at(x, 0);
                if (clip.isInside(p)) step(region, p, Direction.SOUTH);
            }
        } else {
            platform(region, clip, plan);
        }
    }

    private Plan choose(WorldGenRegion region, boolean tryStreet) {
        if (tryStreet && flat(region)) return Plan.STREET;
        if (nearBank(region)) return Plan.ROAD;
        for (int x = 5; x <= 8; x++) {
            for (int z = 0; z < 3; z++) {
                if (!clear(region, at(x, z), 3)) return Plan.PLATFORM;
            }
        }
        if (outlet(region, 5, 3, Direction.SOUTH, 4)) return Plan.FORWARD;
        if (outlet(region, 4, 0, Direction.WEST, 3)) return Plan.LOW_X;
        if (outlet(region, 9, 0, Direction.EAST, 3)) return Plan.HIGH_X;
        return Plan.PLATFORM;
    }

    private boolean nearBank(WorldGenRegion region) {
        for (int x = 5; x <= 8; x++) {
            var p = at(x, 0);
            if (!region.getFluidState(p).isEmpty() || !landing(region, p, turn.rotate(Direction.SOUTH))) return false;
            for (int z = 2; z <= 3; z++) {
                var edge = at(x, z);
                if (!ground(region, edge) && !ground(region, edge.below())) return false;
            }
        }
        return true;
    }

    private boolean flat(WorldGenRegion region) {
        for (int x = 0; x < 14; x++) {
            for (int z = 0; z < 13; z++) {
                var p = at(x, z);
                if (!ground(region, p.below()) || !ground(region, p) || !clear(region, p, 6)) return false;
            }
        }
        for (int x = 5; x <= 8; x++) {
            var p = at(x, 13);
            if (!ground(region, p) || !clear(region, p, 3)) return false;
        }
        return true;
    }

    private static boolean ground(WorldGenRegion region, BlockPos p) {
        var state = region.getBlockState(p);
        return (state.is(BlockTags.GRASS_BLOCKS) || state.is(BlockTags.DIRT) || state.is(BlockTags.BASE_STONE_OVERWORLD)
                || state.is(Blocks.SAND) || state.is(Blocks.GRAVEL) || state.is(Blocks.CLAY)) && state.getFluidState().isEmpty()
                && state.isCollisionShapeFullBlock(region, p);
    }

    private static boolean clear(WorldGenRegion region, BlockPos floor, int height) {
        for (int h = 1; h <= height; h++) {
            var p = floor.above(h);
            var state = region.getBlockState(p);
            if (!state.isAir() && !(state.canBeReplaced() && state.getFluidState().isEmpty()
                    && state.getCollisionShape(region, p).isEmpty())) return false;
        }
        return true;
    }

    private static boolean landing(WorldGenRegion region, BlockPos first, Direction out) {
        // Two rows within one block of the deck can still be two blocks apart.
        int previous = 0;
        for (int row = 0; row < 2; row++) {
            var p = first.relative(out, row);
            int y = 1;
            while (y >= -1 && !ground(region, p.above(y))) y--;
            if (y < -1 || Math.abs(y - previous) > 1 || !clear(region, p.above(y), 3)) return false;
            previous = y;
        }
        return true;
    }

    private boolean outlet(WorldGenRegion region, int x, int z, Direction out, int width) {
        var direction = turn.rotate(out);
        for (int i = 0; i < width; i++) {
            var p = out == Direction.SOUTH ? at(x + i, z) : at(x, z + i);
            if (!region.getFluidState(p).isEmpty() || !clear(region, p, 3)
                    || !landing(region, p.relative(direction), direction)) return false;
        }
        // A thin shelf along a cliff is not a safe side landing.
        if (out == Direction.SOUTH) return true;
        var corner = at(x, 3).relative(direction, 2);
        return ground(region, corner) || ground(region, corner.below());
    }

    private void step(WorldGenRegion region, BlockPos p, Direction out) {
        var direction = turn.rotate(out);
        var next = p.relative(direction);
        boolean up = ground(region, next.above()) || ground(region, p.above());
        boolean down = !ground(region, next) && !up;
        var stairs = Blocks.STONE_BRICK_STAIRS.defaultBlockState();
        region.setBlock(p, down ? stairs.setValue(StairBlock.FACING, direction.getOpposite())
                : Blocks.POLISHED_ANDESITE.defaultBlockState(), UPDATE);
        if (up) region.setBlock(p.above(), stairs.setValue(StairBlock.FACING, direction), UPDATE);
    }

    private void platform(WorldGenRegion region, BoundingBox clip, Plan plan) {
        for (int x = 4; x <= 9; x++) {
            for (int z = 0; z <= 3; z++) {
                var p = at(x, z);
                if (!clip.isInside(p)) continue;
                var surface = region.getBlockState(p);
                if (surface != WATER && !ground(region, p) && !clear(region, p.below(), 1)) continue;
                if (z == 3 && (x == 4 || x == 9)) pier(region, p);
                if (p.getY() > region.getSeaLevel() + 3 && region.getBlockState(p.below()).isAir()) {
                    region.setBlock(p.below(), Blocks.STONE_BRICKS.defaultBlockState(), UPDATE);
                }
                if (plan == Plan.FORWARD && z == 3 && x > 4 && x < 9) step(region, p, Direction.SOUTH);
                else if (plan == Plan.LOW_X && x == 4 && z < 3) step(region, p, Direction.WEST);
                else if (plan == Plan.HIGH_X && x == 9 && z < 3) step(region, p, Direction.EAST);
                else {
                    var deck = surface == WATER ? Blocks.STONE_BRICK_SLAB.defaultBlockState()
                            .setValue(SlabBlock.TYPE, SlabType.TOP).setValue(SlabBlock.WATERLOGGED, true)
                            : Blocks.POLISHED_ANDESITE.defaultBlockState();
                    region.setBlock(p, deck, UPDATE);
                    if (x == 4 || x == 9 || z == 3) {
                        boolean wet = region.getBlockState(p.above()) == WATER;
                        if (wet || clear(region, p, 1)) region.setBlock(p.above(),
                                rail(x, z, plan).setValue(WallBlock.WATERLOGGED, wet).rotate(turn), UPDATE);
                    }
                }
            }
        }
    }

    private static BlockState rail(int x, int z, Plan plan) {
        var state = Blocks.STONE_BRICK_WALL.defaultBlockState();
        if ((x == 4 && plan != Plan.LOW_X) || (x == 9 && plan != Plan.HIGH_X)) {
            state = state.setValue(WallBlock.NORTH, WallSide.LOW);
            if (z < 3) state = state.setValue(WallBlock.SOUTH, WallSide.LOW);
        }
        if (z == 3 && plan != Plan.FORWARD) {
            if (x < 9) state = state.setValue(WallBlock.EAST, WallSide.LOW);
            if (x > 4) state = state.setValue(WallBlock.WEST, WallSide.LOW);
        }
        return state;
    }

    private static void pier(WorldGenRegion region, BlockPos floor) {
        var bed = floor.below();
        while (floor.getY() - bed.getY() <= MAX_PILE && bed.getY() >= region.getMinY()) {
            var state = region.getBlockState(bed);
            if (!state.isAir() && state != WATER) break;
            bed = bed.below();
        }
        if (floor.getY() - bed.getY() > MAX_PILE || !ground(region, bed)) return;
        for (var p = floor.below(); p.getY() > bed.getY(); p = p.below()) {
            var pile = region.getBlockState(p).isAir() ? Blocks.STONE_BRICKS.defaultBlockState()
                    : Blocks.STONE_BRICK_WALL.defaultBlockState().setValue(WallBlock.WATERLOGGED, true);
            region.setBlock(p, pile, UPDATE);
        }
    }
}
