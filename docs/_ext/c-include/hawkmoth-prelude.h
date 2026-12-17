/* Included before each header that Hawkmoth parses, see README.md.

   Some DLite headers are not self-contained, but expect that standard
   headers or other DLite headers are included first.  This file provides
   what they need, without including any DLite headers (which would make
   their include guards hide the content of the header being documented).
*/
#include <stddef.h>
#include <stdio.h>

typedef struct _DLiteInstance DLiteInstance;
typedef enum _DLiteType DLiteType;
typedef struct _FUPaths FUPaths;
