from Pyro4 import expose
import base64
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class Solver:
    def __init__(self, workers=None, input_file_name=None, output_file_name=None):
        self.workers = workers or []
        self.input_file_name = input_file_name
        self.output_file_name = output_file_name
        logger.info("Solver initialized with {} workers".format(len(self.workers)))
        logger.info("Input file: {}".format(input_file_name))
        logger.info("Output file: {}".format(output_file_name))

    def solve(self):
        logger.info("=" * 60)
        logger.info("Job Started")
        logger.info("Workers available: {}".format(len(self.workers)))
        
        try:
            # Read base64 encoded PGM
            logger.info("Reading input file: {}".format(self.input_file_name))
            with open(self.input_file_name, "r") as f:
                b64_data = f.read().strip()
            
            logger.info("Base64 data length: {} characters".format(len(b64_data)))
            
            # Decode base64 to PGM format
            pgm_data = base64.b64decode(b64_data).decode()
            pgm_lines = pgm_data.splitlines()
            logger.info("Decoded PGM has {} lines".format(len(pgm_lines)))
            
            # Parse PGM
            img, width, height, maxval = self.read_pgm(pgm_lines)
            logger.info("Image dimensions: {}x{}, max value: {}".format(width, height, maxval))
            
            # Split image vertically among workers
            workers_n = max(1, len(self.workers))
            base_w = width // workers_n
            logger.info("Splitting image into {} vertical chunks".format(workers_n))
            logger.info("Base chunk width: {} pixels".format(base_w))
            
            # First, dispatch all chunks to workers (async)
            futures = []
            for i in range(workers_n):
                x0 = i * base_w
                x1 = (i + 1) * base_w if i < workers_n - 1 else width
                chunk_width = x1 - x0
                
                logger.info("Worker {}: Processing columns {} to {} (width: {})".format(
                    i, x0, x1, chunk_width))
                
                # Extract vertical chunk
                chunk = [row[x0:x1] for row in img]
                
                if self.workers:
                    # Distributed processing - returns FutureResult
                    logger.info("Sending chunk {} to remote worker".format(i))
                    future = self.workers[i].mymap(chunk)
                    futures.append(future)
                else:
                    # Local processing - returns actual result
                    logger.info("Processing chunk {} locally".format(i))
                    result = self.mymap(chunk)
                    futures.append(result)
                    logger.info("Local processing of chunk {} completed".format(i))
            
            # Now collect all results (wait for async operations to complete)
            mapped = []
            for i, future in enumerate(futures):
                if self.workers:
                    logger.info("Waiting for worker {} result...".format(i))
                    result = future.value  # This blocks until the result is ready
                    mapped.append(result)
                    logger.info("Worker {} completed processing".format(i))
                else:
                    # Already computed locally
                    mapped.append(future)
            
            # Reduce: stitch chunks back together
            logger.info("Reducing results - stitching chunks together")
            full = self.myreduce(mapped)
            logger.info("Final image dimensions: {}x{}".format(len(full[0]), len(full)))
            
            # Write output PGM
            logger.info("Writing output to: {}".format(self.output_file_name))
            self.write_pgm(full, self.output_file_name)
            
            logger.info("Output saved successfully to {}".format(self.output_file_name))
            logger.info("Job Finished")
            logger.info("=" * 60)
            
        except Exception as e:
            logger.error("Error during processing: {}".format(str(e)), exc_info=True)
            raise

    @staticmethod
    @expose
    def mymap(chunk):
        """Apply Sobel edge detection to a chunk of the image"""
        # Sobel kernels for edge detection
        kx = [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]
        ky = [[1, 2, 1], [0, 0, 0], [-1, -2, -1]]
        
        h = len(chunk)
        w = len(chunk[0]) if h > 0 else 0
        
        logger.debug("mymap: Processing chunk of size {}x{}".format(w, h))
        
        out = [[0] * w for _ in range(h)]
        
        # Apply Sobel operator (skip borders)
        for y in range(1, h - 1):
            for x in range(1, w - 1):
                # Calculate gradients
                gx = sum(kx[dy][dx] * chunk[y - 1 + dy][x - 1 + dx] 
                        for dy in range(3) for dx in range(3))
                gy = sum(ky[dy][dx] * chunk[y - 1 + dy][x - 1 + dx] 
                        for dy in range(3) for dx in range(3))
                
                # Gradient magnitude
                out[y][x] = min(255, int((gx**2 + gy**2)**0.5))
        
        logger.debug("mymap: Completed processing chunk")
        return out

    @staticmethod
    @expose
    def myreduce(mapped):
        """Stitch vertically split chunks back together"""
        if not mapped:
            logger.warning("myreduce: No chunks to reduce")
            return []
        
        h = len(mapped[0])
        logger.debug("myreduce: Stitching {} chunks of height {}".format(len(mapped), h))
        
        full = []
        for y in range(h):
            row = []
            for chunk in mapped:
                row.extend(chunk[y])
            full.append(row)
        
        logger.debug("myreduce: Final image width: {}".format(len(full[0])))
        return full

    @staticmethod
    def read_pgm(lines):
        """Parse PGM (Portable Gray Map) P2 format"""
        logger.debug("Parsing PGM data")
        
        # Check magic number
        if not lines or lines[0].strip() != "P2":
            error_msg = "Invalid PGM format: expected 'P2', got '{}'".format(
                lines[0] if lines else 'empty')
            raise ValueError(error_msg)
        
        idx = 1
        # Skip comments
        while idx < len(lines) and lines[idx].strip().startswith("#"):
            logger.debug("Skipping comment: {}".format(lines[idx]))
            idx += 1
        
        # Read dimensions
        width, height = map(int, lines[idx].split())
        logger.debug("Image dimensions: {}x{}".format(width, height))
        
        # Read max grayscale value
        maxval = int(lines[idx + 1])
        logger.debug("Max grayscale value: {}".format(maxval))
        
        # Read pixel data
        data_lines = lines[idx + 2:]
        data = [int(x) for l in data_lines for x in l.split() if x.strip()]
        
        expected_pixels = width * height
        if len(data) != expected_pixels:
            logger.warning("Pixel count mismatch: expected {}, got {}".format(
                expected_pixels, len(data)))
        
        # Convert to 2D array
        img = [data[i * width:(i + 1) * width] for i in range(height)]
        
        return img, width, height, maxval

    @staticmethod
    def write_pgm(img, path):
        """Write image in PGM P2 format"""
        h = len(img)
        w = len(img[0]) if h > 0 else 0
        
        if h == 0 or w == 0:
            logger.error("Cannot write empty image")
            raise ValueError("Image is empty")
        
        maxval = max(max(row) for row in img)
        logger.debug("Writing PGM: {}x{}, maxval={}".format(w, h, maxval))
        
        with open(path, "w") as f:
            f.write("P2\n")
            f.write("{} {}\n".format(w, h))
            f.write("{}\n".format(maxval))
            for row in img:
                f.write(" ".join(str(x) for x in row) + "\n")
        
        logger.debug("Successfully wrote {}".format(path))
